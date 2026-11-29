"""Exécuter un atelier dans le processus Python local de l’élève, puis exporter le rapport."""
import argparse
import hashlib
from importlib import import_module
import json
import os
from pathlib import Path

from .baselines import additive_unigram
from .lab import trace_experiment

TOKENS = ["mer", "vent", "mer", "sable", "vent", "mer"]
VOCABULARY = ("mer", "vent", "sable", "lune")


def unigram(count):
    counts = count(TOKENS[:])
    return {"tokens": TOKENS, "effectifs": counts,
            "probabilites": additive_unigram(counts, VOCABULARY)}


def attention(mask):
    matrix = mask(3)
    if type(matrix) is not list or not all(type(row) is list for row in matrix):
        raise ValueError("Tableau de tableaux attendu")
    return trace_experiment(allowed=matrix)


COMPONENTS = {"P03": ("frequences", unigram), "T04": ("masque_causal", attention)}


def evaluate(mission, function, source_sha256):
    if not __debug__:
        raise RuntimeError("Les assertions des ateliers doivent être actives")
    _, consumer = COMPONENTS[mission]
    check = import_module(f"ateliers.{mission}.contrat").verifier
    try:
        check(function)
        status = "PASS"
    except AssertionError:
        status = "FAIL"
    except Exception:
        status = "ERROR"
    try:
        model = consumer(function)
    except Exception:
        model = None
    return {"schema": 1, "mission": mission, "source_sha256": source_sha256,
            "observation": status, "model": model}


def run_file(mission, path):
    # Explicit local execution, equivalent to running the file in Thonny.
    # This module is never imported by an HTTP server or an Albert process.
    if os.environ.get("ALBERT_API_KEY") or os.environ.get("MICROALBERT_KEY"):
        raise RuntimeError("Utiliser un processus élève sans clé Albert")
    name = COMPONENTS[mission][0]
    source = path.read_bytes()
    digest = hashlib.sha256(source).hexdigest()
    try:
        scope = {"__name__": "production_eleve", "__file__": str(path)}
        exec(compile(source, str(path), "exec"), scope)
        return evaluate(mission, scope[name], digest)
    except Exception:
        return {"schema": 1, "mission": mission, "source_sha256": digest,
                "observation": "ERROR", "model": None}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mission", choices=COMPONENTS)
    parser.add_argument("source", type=Path)
    parser.add_argument("rapport", type=Path)
    args = parser.parse_args()
    if args.source.resolve() == args.rapport.resolve():
        parser.error("Choisir un fichier de rapport différent du programme")
    try:
        report = run_file(args.mission, args.source)
    except (OSError, RuntimeError) as error:
        parser.error(str(error))
    args.rapport.write_text(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n")
    print("Rapport local", args.rapport)


if __name__ == "__main__":
    main()
