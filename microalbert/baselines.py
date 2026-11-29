"""Modèles n-grammes additifs, à comparer sur les mêmes cibles."""
import math


def additive_unigram(counts, vocabulary, alpha=1.0):
    """Prépare un unigramme à partir d’effectifs déjà calculés."""
    vocabulary = tuple(vocabulary)
    if not vocabulary or len(set(vocabulary)) != len(vocabulary):
        raise ValueError("Vocabulaire vide ou non unique")
    if not math.isfinite(alpha) or alpha <= 0:
        raise ValueError("Lissage strictement positif attendu")
    if type(counts) is not dict or any(
        key not in vocabulary or type(value) is not int or value < 1 for key, value in counts.items()
    ):
        raise ValueError("Dictionnaire d’effectifs positifs attendu")
    total = sum(counts.values()) + alpha * len(vocabulary)
    return {token: (counts.get(token, 0) + alpha) / total for token in vocabulary}


def fit(documents, vocab_size, order, alpha=1.0):
    if type(vocab_size) is not int or vocab_size < 1 or order not in (1, 2, 3):
        raise ValueError("Vocabulaire ou ordre invalide")
    if not math.isfinite(alpha) or alpha <= 0:
        raise ValueError("Lissage strictement positif attendu")
    counts, totals = {}, {}
    for document in documents:
        validate_ids(document, vocab_size)
        for i in range(1, len(document)):
            context = tuple(document[max(0, i - order + 1):i])
            pair = (context, document[i])
            counts[pair] = counts.get(pair, 0) + 1
            totals[context] = totals.get(context, 0) + 1

    def probability(prefix, target):
        validate_ids([*prefix, target], vocab_size)
        context = tuple(prefix[max(0, len(prefix) - order + 1):])
        return (counts.get((context, target), 0) + alpha) / (totals.get(context, 0) + alpha * vocab_size)

    return probability


def validate_ids(tokens, vocab_size):
    if any(type(token) is not int or not 0 <= token < vocab_size for token in tokens):
        raise ValueError("Token hors vocabulaire")


def loss(probability, x, y, mask):
    active = []
    for sequence, targets, flags in zip(x, y, mask):
        for i, (target, flag) in enumerate(zip(targets, flags)):
            if flag:
                active.append(-math.log(probability(sequence[:i + 1], target)))
    if not active:
        raise ValueError("Aucune cible valide")
    return sum(active) / len(active)
