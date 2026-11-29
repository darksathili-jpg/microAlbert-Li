"""Socrate des deux tranches. Exécution distincte du processus élève."""
import argparse
import json
import os
import time
import random
from pathlib import Path
import re
import urllib.request
import urllib.error

API = "https://albert.api.etalab.gouv.fr/v1"
QUESTIONS = {
    "P03": {
        "PASS": ("Que représentent les clés et les valeurs ?", "Comment vérifier les ex æquo sur un nouveau corpus ?"),
        "FAIL": ("Que vaut l’effectif après la deuxième occurrence ?", "Compare le dictionnaire obtenu au résultat attendu."),
        "ERROR": ("Quelle ligne de ton programme Thonny signale-t-il ?", "Ton fichier définit-il la fonction attendue ?"),
    },
    "T04": {
        "PASS": ("Pourquoi changer le dernier token conserve-t-il les premiers logits ?", "Qu’observes-tu sur les poids au-dessus de la diagonale ?"),
        "FAIL": ("À quelles clés la première requête doit-elle accéder ?", "Que montre le masque de taille 1 ?"),
        "ERROR": ("Ton tableau contient-il une ligne pour chaque requête ?", "Quelle ligne Thonny signale-t-il ?"),
    },
}
EXIT = "Reprends le cas minimal sur papier avec la fiche, puis demande un regard à l’enseignant."


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class Albert:
    def __init__(self, model, key):
        if not re.fullmatch(r"[\w./-]{1,120}", model) or not key:
            raise ValueError("Modèle et clé autorisés requis")
        self.model, self.key = model, key
        self.opener = urllib.request.build_opener(NoRedirect())

    def request(self, path, payload=None):
        data = json.dumps(payload).encode() if payload is not None else None
        request = urllib.request.Request(API + path, data=data, headers={
            "Authorization": "Bearer " + self.key, "Content-Type": "application/json"})
        deadline = time.monotonic() + 12
        for attempt in range(2):
            try:
                with self.opener.open(request, timeout=max(.1, deadline - time.monotonic())) as response:
                    return json.loads(response.read(65537))
            except urllib.error.HTTPError as error:
                if attempt or (error.code != 429 and not 500 <= error.code <= 599):
                    raise
                retry_after = error.headers.get("Retry-After", "")
                delay = min(1, int(retry_after)) if retry_after.isdecimal() else .25
                if deadline - time.monotonic() < 2:
                    raise
                time.sleep(delay + random.uniform(0, .1))

    def models(self):
        return [entry["id"] for entry in self.request("/models")["data"]]

    def choose(self, context):
        response = self.request("/chat/completions", {
            "model": self.model, "stream": False, "max_tokens": 48, "temperature": 0,
            "messages": [{"role": "system", "content": 'Choisis une intervention du tableau. Réponds seulement par {"choice":"ID"}.'},
                         {"role": "user", "content": json.dumps(context, ensure_ascii=False)}]})
        return response["choices"][0]["message"]["content"]


class SimulatedAlbert:
    model = "albert-simulation-v05"

    def choose(self, context):
        return json.dumps({"choice": context["choices"][-1]["id"]})


def parse_choice(raw, candidates):
    if not isinstance(raw, str) or len(raw) > 256:
        raise ValueError("Réponse hors format")
    pairs = json.loads(raw, object_pairs_hook=lambda items: items)
    if (not isinstance(pairs, list) or len(pairs) != 1 or type(pairs[0]) is not tuple
            or pairs[0][0] != "choice" or not isinstance(pairs[0][1], str)
            or pairs[0][1] not in candidates):
        raise ValueError("Choix inadmissible")
    return pairs[0][1]


def intervene(mission, observation, used=(), intent="aide", provider=None):
    if mission not in QUESTIONS or observation not in QUESTIONS[mission]:
        raise ValueError("Observation de studio invalide")
    if intent == "corrige":
        return {"mode": "Remédiation locale", "model": None, "id": None,
                "text": "Quel test te permettrait de vérifier ta prochaine hypothèse ? " + EXIT}
    prefix = f"{mission}.{observation}."
    choices = {prefix + str(i): text for i, text in enumerate(QUESTIONS[mission][observation])}
    choices = {key: text for key, text in choices.items() if key not in used}
    if not choices or intent == "blocage":
        return {"mode": "Remédiation locale", "model": None, "id": None, "text": EXIT}
    key = next(iter(choices))
    mode, model = "Secours hors ligne", None
    if provider is not None and len(choices) >= 2:
        context = {"mission": mission, "observation": observation,
                   "choices": [{"id": k, "question": q} for k, q in choices.items()]}
        try:
            key = parse_choice(provider.choose(context), choices)
            mode = "Albert simulé" if isinstance(provider, SimulatedAlbert) else "Albert API"
            model = provider.model
        except (ValueError, TypeError, KeyError, IndexError, OSError):
            pass
    return {"mode": mode, "model": model, "id": key, "text": choices[key]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rapport", type=Path)
    parser.add_argument("sortie", type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--simulation", action="store_true")
    mode.add_argument("--albert-autorise", action="store_true")
    parser.add_argument("--used", action="append", default=[])
    parser.add_argument("--intention", choices=("aide", "corrige", "blocage"), default="aide")
    args = parser.parse_args()
    report = json.loads(args.rapport.read_text())
    provider = SimulatedAlbert() if args.simulation else None
    if args.albert_autorise:
        if os.environ.get("MICROALBERT_AUTORISATION") != "confirmee":
            parser.error("Autorisation institutionnelle requise")
        try:
            candidate = Albert(os.environ.get("ALBERT_MODEL", ""), os.environ.get("ALBERT_API_KEY", ""))
            if candidate.model in candidate.models():
                provider = candidate
        except (OSError, ValueError, TypeError, KeyError):
            pass
    result = intervene(report["mission"], report["observation"], args.used, args.intention, provider)
    export = {"mission": report["mission"], "source_sha256": report["source_sha256"], **result}
    args.sortie.write_text(json.dumps(export, ensure_ascii=False, indent=2) + "\n")


if __name__ == "__main__":
    main()
