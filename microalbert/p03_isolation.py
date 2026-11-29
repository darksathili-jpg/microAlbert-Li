"""Exécution P03 à travers un conteneur Docker rootless, à image fixée."""
import hashlib
import json
import re
import subprocess
import threading
import uuid

from .baselines import additive_unigram

CASES = ([], ["mer", "vent", "mer"], ["x"] * 4, ["", "a", ""], ["É", "é", "É"])
VOCAB = ("mer", "vent", "soleil", "lune")
SLOT = threading.BoundedSemaphore(1)
# Executed only inside the disposable container. The trusted process checks the
# returned data against independent expectations and never executes the source.
WORKER = """
import contextlib, json, os
read = json.load
emit = json.dumps
job = read(__import__('sys').stdin)
scope = {'__name__': 'eleve'}
with open(os.devnull, 'w') as quiet, contextlib.redirect_stdout(quiet), contextlib.redirect_stderr(quiet):
    try:
        exec(compile(job['source'], 'frequences.py', 'exec'), scope)
        fn = scope['frequences']
        result = []
        for tokens in job['inputs']:
            before = tokens[:]
            value = fn(tokens)
            if type(value) is not dict or any(type(k) is not str or type(v) is not int for k,v in value.items()):
                raise ValueError()
            result.append({'counts': value, 'unchanged': tokens == before})
        answer = {'rows': result}
        if job['assertions'].strip():
            try:
                exec(compile(job['assertions'], 'tests.py', 'exec'), {'frequences': fn})
                answer['student_assertions'] = 'PASS'
            except BaseException:
                answer['student_assertions'] = 'FAIL'
    except BaseException as error:
        answer = {'error': type(error).__name__}
print(emit(answer))
"""


def counts(tokens):
    result = {}
    for token in tokens:
        result[token] = result.get(token, 0) + 1
    return result


class Runner:
    def __init__(self, image):
        if not re.fullmatch(r"sha256:[0-9a-f]{64}", image):
            raise ValueError("Une image locale immuable est requise")
        security = subprocess.check_output(["docker", "info", "--format", "{{json .SecurityOptions}}"],
                                           text=True, timeout=5)
        if "name=rootless" not in json.loads(security):
            raise ValueError("Docker rootless requis")
        metadata = subprocess.check_output(["docker", "image", "inspect", "--format",
                                            "{{json .Config.Volumes}}", image], text=True, timeout=5)
        if json.loads(metadata):
            raise ValueError("Image déclarant un volume refusée")
        self.image = image

    def call(self, source, inputs, assertions):
        if not SLOT.acquire(blocking=False):
            raise ValueError("Une exécution est déjà en cours")
        name = "microalbert-p03-" + uuid.uuid4().hex
        cmd = ["docker", "run", "--rm", "--pull", "never", "--name", name, "--init",
               "--network", "none", "--read-only", "--cap-drop", "ALL",
               "--security-opt", "no-new-privileges", "--user", "65534:65534",
               "--pids-limit", "16", "--memory", "64m", "--memory-swap", "64m", "--cpus", "0.5",
               "--ulimit", "nofile=32:32", "--ulimit", "fsize=65536:65536",
               "--log-driver", "none", "-i", self.image, "python", "-I", "-B", "-c", WORKER]
        try:
            proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                    stderr=subprocess.DEVNULL)
            timer = threading.Timer(5, proc.kill)
            timer.start()
            try:
                proc.stdin.write(json.dumps({"source": source, "inputs": inputs, "assertions": assertions}).encode())
                proc.stdin.close()
                output = proc.stdout.read(32769)
                if len(output) > 32768:
                    proc.kill()
                    raise ValueError("Sortie trop volumineuse")
                if proc.wait(timeout=2):
                    raise ValueError("Exécution interrompue ou isolateur indisponible")
            finally:
                timer.cancel()
                proc.stdout.close()
                if proc.poll() is None:
                    proc.kill()
                    proc.wait()
            return json.loads(output)
        finally:
            try:
                subprocess.run(["docker", "rm", "-f", name], capture_output=True, timeout=4)
            finally:
                SLOT.release()


def run(runner, source, tokens, alpha, transfer=False, assertions=""):
    if not isinstance(source, str) or len(source.encode()) > 8192:
        raise ValueError("Programme limité à 8 Kio")
    if type(assertions) is not str or len(assertions.encode()) > 4096:
        raise ValueError("Assertions limitées à 4 Kio")
    if (type(tokens) is not list or len(tokens) > 200 or
        any(type(token) is not str or len(token) > 80 for token in tokens)):
        raise ValueError("Tableau de chaînes invalide")
    if type(alpha) is not int or alpha not in (0, 1):
        raise ValueError("Lissage invalide")
    if transfer:
        tokens = ["nord", "sud", "nord", "est", "sud"]
    result = {"execution_id": uuid.uuid4().hex, "source_sha256": hashlib.sha256(source.encode()).hexdigest()}
    answer = runner.call(source, [*CASES, tokens], assertions)
    if type(answer) is not dict:
        raise ValueError("Réponse invalide")
    if "error" in answer:
        return {**result, "observation": "ERROR", "error": str(answer["error"])[:40]}
    rows = answer["rows"]
    if type(rows) is not list or len(rows) != len(CASES) + 1 or any(
        type(row) is not dict or type(row.get("unchanged")) is not bool
        or type(row.get("counts")) is not dict
        or any(type(value) is not int for value in row["counts"].values()) for row in rows
    ):
        raise ValueError("Réponse d’exécution incomplète")
    tests = [row["unchanged"] is True and row["counts"] == counts(case)
             for case, row in zip(CASES, rows)]
    last = rows[-1]
    effects = last["counts"]
    model = None
    if (last["unchanged"] is True and type(effects) is dict and set(effects) == set(tokens)
        and all(type(v) is int and v > 0 for v in effects.values()) and sum(effects.values()) == len(tokens)):
        if (tokens or alpha) and not transfer and set(tokens) <= set(VOCAB):
            model = additive_unigram(effects, VOCAB, alpha) if alpha else {
                key: effects.get(key, 0) / len(tokens) for key in VOCAB}
    return {**result, "observation": "PASS" if all(tests) else "FAIL", "tests": tests,
            "effectifs": effects, "distribution": model,
            "assertions_eleve": answer.get("student_assertions") if assertions else None,
            "maxima": [t for t, n in effects.items() if n == max(effects.values())] if transfer and effects else []}
