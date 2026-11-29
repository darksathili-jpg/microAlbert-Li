"""GPT causal en Python pur avec différentiation scalaire en mode inverse."""
import math

from .model import validate_batch


class Value:
    def __init__(self, data, parents=()):
        self.data = float(data)
        self.parents = parents
        self.grad = 0.0

    def __add__(self, other):
        if isinstance(other, Value):
            return Value(self.data + other.data, ((self, 1), (other, 1)))
        return Value(self.data + other, ((self, 1),))

    __radd__ = __add__

    def __mul__(self, other):
        if isinstance(other, Value):
            return Value(self.data * other.data, ((self, other.data), (other, self.data)))
        return Value(self.data * other, ((self, other),))

    __rmul__ = __mul__

    def power(self, exponent):
        return Value(self.data ** exponent, ((self, exponent * self.data ** (exponent - 1)),))

    def exp(self):
        result = math.exp(self.data)
        return Value(result, ((self, result),))

    def log(self):
        return Value(math.log(self.data), ((self, 1 / self.data),))

    def relu(self):
        return Value(max(0, self.data), ((self, int(self.data > 0)),))

    def parents_first(self):
        order, seen, pending = [], set(), [(self, False)]
        while pending:
            node, expanded = pending.pop()
            if expanded:
                order.append(node)
            elif node not in seen:
                seen.add(node)
                pending.append((node, True))
                pending.extend((parent, False) for parent, _ in node.parents)
        return order

    def backward(self, traversal=None):
        order = self.parents_first() if traversal is None else traversal(self)
        for node in order:
            node.grad = 0.0
        self.grad = 1.0
        for node in reversed(order):
            for parent, slope in node.parents:
                parent.grad += node.grad * slope


def map_values(fn, data):
    if isinstance(data, (list, tuple)):
        return [map_values(fn, item) for item in data]
    return fn(data)


def shape(data):
    if not isinstance(data, (list, tuple)):
        if type(data) not in (int, float) or not math.isfinite(data):
            raise ValueError("Poids non fini ou non numérique")
        return ()
    children = {shape(item) for item in data}
    if len(children) != 1:
        raise ValueError("Poids irréguliers")
    return (len(data), *children.pop())


def dot(left, right):
    return sum(a * b for a, b in zip(left, right))


def linear(rows, matrix):
    return [[dot(row, column) for column in zip(*matrix)] for row in rows]


def rms(rows, scale):
    output = []
    for row in rows:
        inverse = (dot(row, row) * (1 / len(row)) + 1e-5).power(-0.5)
        output.append([item * inverse * weight for item, weight in zip(row, scale)])
    return output


def add(left, right):
    return [[a + b for a, b in zip(x, y)] for x, y in zip(left, right)]


def stable_exp(row):
    maximum = max(item.data for item in row)
    return [(item + (-maximum)).exp() for item in row], maximum


def attention(q, k, v, allowed, product=dot):
    width = len(q[0])
    scores = [[product(query, key) * (width ** -0.5) for key in k] for query in q]
    weights = []
    for row, visible in zip(scores, allowed):
        exponentials, _ = stable_exp([item for item, flag in zip(row, visible) if flag])
        inverse = sum(exponentials).power(-1)
        active = iter(exponentials)
        weights.append([next(active) * inverse if flag else Value(0) for flag in visible])
    return scores, weights, linear(weights, v)


def causal_mask(size):
    if type(size) is not int or size < 1:
        raise ValueError("Taille positive entière requise")
    return [[key <= query for key in range(size)] for query in range(size)]


def forward(config, p, ids, allowed=None, *, product=dot, project=linear, residual=add, combine=None):
    t = len(ids)
    dh = config.d // config.h
    mask = causal_mask(t) if allowed is None else allowed
    x = add([p["token"][i] for i in ids], p["position"][:t])
    trace = {"embedding": x}
    for layer in range(config.L):
        prefix = f"block.{layer}."
        normalized = rms(x, p[prefix + "n1"])
        qkv = []
        for name in ("q", "k", "v"):
            projected = project(normalized, p[prefix + name])
            heads = [[row[start:start + dh] for row in projected]
                     for start in range(0, config.d, dh)]
            qkv.append(heads)
            trace[prefix + name] = heads
        attended = [attention(q, k, v, mask, product) for q, k, v in zip(*qkv)]
        scores, weights, contexts = zip(*attended)
        context = [sum(parts, []) for parts in zip(*contexts)] if combine is None else combine(contexts)
        res1 = residual(x, linear(context, p[prefix + "o"]))
        hidden = linear(rms(res1, p[prefix + "n2"]), p[prefix + "up"])
        res2 = residual(res1, linear(map_values(Value.relu, hidden), p[prefix + "down"]))
        for name, result in zip(("scores", "weights", "context", "res1", "res2"),
                                (scores, weights, context, res1, res2)):
            trace[prefix + name] = result
        x = res2
    logits = [[dot(row, token) for token in p["token"]]
              for row in rms(x, p["final.scale"])]
    return logits, trace


def parameters(config, weights):
    shapes = config.shapes()
    if set(weights) != set(shapes) or any(shape(weights[k]) != s for k, s in shapes.items()):
        raise ValueError("Formes des poids invalides")
    return {name: map_values(Value, tensor) for name, tensor in weights.items()}


def trace_sequence(config, weights, sequence, allowed=None, *, overrides=None):
    if not 1 <= len(sequence) <= config.T or any(
        type(token) is not int or not 0 <= token < config.V for token in sequence
    ):
        raise ValueError("Séquence ou identifiant invalide")
    if allowed is not None:
        size = len(sequence)
        if len(allowed) != size or any(
            len(row) != size or not any(row) or any(type(flag) is not bool for flag in row)
            for row in allowed
        ):
            raise ValueError("Masque booléen carré avec au moins une clé par ligne attendu")
    logits, trace = forward(config, parameters(config, weights), sequence, allowed, **(overrides or {}))
    return {name: map_values(lambda value: value.data, [tensor])
            for name, tensor in {"logits": logits, **trace}.items()}


def evaluate(config, weights, ids, targets, mask, *, overrides=None, traversal=None):
    count = validate_batch(config, ids, targets, mask)
    p = parameters(config, weights)
    logits, trace = [], {}
    losses = []
    for sequence, target, valid in zip(ids, targets, mask):
        rows, observations = forward(config, p, sequence, **(overrides or {}))
        logits.append(rows)
        for key, value in observations.items():
            trace.setdefault(key, []).append(value)
        for row, index, include in zip(rows, target, valid):
            if include:
                exponentials, maximum = stable_exp(row)
                losses.append(sum(exponentials).log() + maximum + row[index] * -1)
    loss = sum(losses) * (1 / count)
    loss.backward(traversal)
    return {"logits": map_values(lambda v: v.data, logits),
            "trace": {name: map_values(lambda v: v.data, value) for name, value in trace.items()},
            "loss": loss.data,
            "grads": {name: map_values(lambda v: v.grad, value) for name, value in p.items()}}
