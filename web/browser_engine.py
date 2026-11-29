"""Adaptateur Pyodide pour le contrat P03 natif."""
import contextlib
import io
import json
import sys

from microalbert.p03_isolation import WORKER, run


class BrowserRunner:
    def call(self, source, inputs, assertions):
        message = json.dumps(dict(source=source, inputs=inputs, assertions=assertions))
        stdout = io.StringIO()
        stdin = sys.stdin
        try:
            sys.stdin = io.StringIO(message)
            with contextlib.redirect_stdout(stdout):
                exec(WORKER, {})
        finally:
            sys.stdin = stdin
        result = stdout.getvalue()
        if len(result.encode()) > 32768:
            raise ValueError("Sortie trop volumineuse")
        return json.loads(result)


def execute(message):
    job = json.loads(message)
    mode = job.pop("mode", "student")
    if mode not in ("reference", "student"):
        raise ValueError("Compteur inconnu")
    if mode == "reference":
        job.update(source="from microalbert.p03_isolation import counts as frequences",
                   assertions="", transfer=False)
    return json.dumps({**run(BrowserRunner(), **job), "mode": mode},
                      ensure_ascii=False, allow_nan=False)
