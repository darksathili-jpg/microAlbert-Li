"""Trace réelle d’un modèle initialisé localement, avec comparaison de préfixe."""
import argparse
import hashlib
import json
from pathlib import Path

from .model import Config, initialize
from .scalar import trace_sequence


def trace_experiment(seed=731, before=(1, 2, 3), after=(1, 2, 4), allowed=None, *, overrides=None):
    config = Config(V=8, T=4, d=4, h=2, L=1)
    weights = initialize(config, seed)
    model_hash = hashlib.sha256(json.dumps([vars(config), weights], sort_keys=True).encode()).hexdigest()
    prefix = 0
    for left, right in zip(before, after):
        if left != right:
            break
        prefix += 1
    runs = []
    for sequence in (before, after):
        ids = [list(sequence)]
        runs.append({"ids": ids, **trace_sequence(config, weights, sequence, allowed, overrides=overrides)})
    return {"model_sha256": model_hash, "configuration": vars(config), "seed": seed,
            "origine": "Poids initialisés localement, sans entraînement",
            "origine_masque": "causal de référence" if allowed is None else "tableau fourni",
            "axes": {"qkv": ["batch", "tête", "position", "dimension"],
                     "scores_poids": ["batch", "tête", "requête", "clé"],
                     "context": ["batch", "position", "dimension"],
                     "logits": ["batch", "position", "token"]},
            "prefix_length": prefix, "prefix_equal":
                runs[0]["logits"][0][:prefix] == runs[1]["logits"][0][:prefix],
            "runs": runs}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--avant", type=int, nargs="+", default=[1, 2, 3])
    parser.add_argument("--apres", type=int, nargs="+", default=[1, 2, 4])
    parser.add_argument("--seed", type=int, default=731)
    parser.add_argument("--masque", type=Path, help="Tableau de booléens JSON pour les deux entrées")
    args = parser.parse_args()
    try:
        allowed = json.loads(args.masque.read_text()) if args.masque else None
        if args.masque and (not isinstance(allowed, list) or
                            not all(isinstance(row, list) for row in allowed)):
            raise ValueError("Le fichier doit contenir un tableau de tableaux")
        report = trace_experiment(args.seed, args.avant, args.apres, allowed)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps(report,
                     ensure_ascii=False, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
