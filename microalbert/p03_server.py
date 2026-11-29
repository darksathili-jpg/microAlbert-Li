"""Pilote local R1. Les graphiques de référence restent hors Git."""
import argparse
from collections import OrderedDict
import hashlib
from html import escape
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import subprocess
from threading import Lock

from .albert_studio import SimulatedAlbert, intervene
from .p03_isolation import Runner, run

MANIFEST = "3b08455a65f70c6da6ce77bd89e58fcb9c0a830b4478526a5070f1eee5e11b99"
OVERLAY = Path(__file__).resolve().parents[1] / "studio/p03/integration.js"


def check_reference(root):
    contents = (root / "MANIFEST.sha256").read_bytes()
    if hashlib.sha256(contents).hexdigest() != MANIFEST:
        raise ValueError("Manifest différent de la référence R1")
    for line in contents.decode().splitlines():
        digest, name = line.split("  ", 1)
        if hashlib.sha256((root / name).read_bytes()).hexdigest() != digest:
            raise ValueError(f"Fichier de référence modifié : {name}")


def html(root):
    page = (root / "prototype/index.html").read_text()
    start = page.index('<div class="state"><b>Recette visuelle')
    end = page.index('</div></article><aside', start)
    page = page[:start] + '<div class="state"><div id="console" role="status">Aucun test exécuté.</div>' + page[end:]
    page = page.replace('src="app.js"', 'src="integration.js"')
    page = page.replace('disabled title="Serveur isolé requis"', 'class="run-python"', 2)
    page = page.replace('id="download" class="secondary">Exporter .py', 'id="download" class="secondary">Charger le défaut')
    page = page.replace("Référence visuelle de l'atelier intégré · exécution Python désactivée dans ce prototype.",
                        "Programme, lance les tests Python puis explique ton résultat.")
    page = page.replace("Les boutons désactivés représentent les actions obligatoires du futur produit local.",
                        "Le calcul et les tests utilisent le programme courant dans un conteneur isolé.")
    page = page.replace("● Calculs Lab en JavaScript · Albert non connecté",
                        "Calculs Python sur demande · Albert simulé")
    page = page.replace("Secours local · fixture", "Secours hors ligne")
    page = page.replace("Questions préparées, pas d'appel Albert.", "Les questions sont sélectionnées localement.")
    page = page.replace("<b>Contrat futur</b>", "<b>Justification</b>")
    page = page.replace("P03 • prototype", "P03 • pilote")
    page = page.replace('id="add">', 'id="run-lab">Calculer avec mon programme</button><button id="add">')
    page = page.replace('id="save"', 'id="run-transfer">Tester le transfert</button><button id="save"')
    page = page.replace('id="total">6', 'id="total">—').replace('id="distinct">3', 'id="distinct">—')
    page = page.replace('</textarea><div class="actions"><button class="run-python"',
                        '</textarea><details><summary>Mes assertions Python</summary>'
                        '<label for="assertions">Ajoute tes propres tests</label>'
                        '<textarea id="assertions" rows="4"></textarea></details>'
                        '<div class="actions"><button class="run-python"', 1)
    lesson = escape((root / "pedagogie/P03_ELEVE.md").read_text())
    marker = '</div></section>\n<section id="lab"'
    page = page.replace(marker, '</div><details class="panel"><summary>Fiche élève complète</summary>'
                        '<pre style="white-space:pre-wrap">' + lesson +
                        '</pre></details></section>\n<section id="lab"', 1)
    return page.encode()


class Handler(BaseHTTPRequestHandler):
    timeout = 5

    def send_content(self, content, kind, status=200):
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'none'; script-src 'self'; "
                         "connect-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self'; "
                         "frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
        self.end_headers()
        self.wfile.write(content)

    @property
    def host(self):
        return f"127.0.0.1:{self.server.server_port}"

    def do_GET(self):
        if self.headers.get("Host") != self.host:
            return self.send_error(403)
        routes = {
            "/": (self.server.document, "text/html; charset=utf-8"),
            "/style.css": ((self.server.root / "prototype/style.css").read_bytes(), "text/css"),
            "/integration.js": (OVERLAY.read_bytes(), "text/javascript"),
            "/assets/microalbert-portrait.png": (
                (self.server.root / "prototype/assets/microalbert-portrait.png").read_bytes(), "image/png"),
        }
        if self.path == "/favicon.ico":
            return self.send_content(b"", "image/x-icon", 204)
        if self.path not in routes:
            return self.send_error(404)
        self.send_content(*routes[self.path])

    def do_POST(self):
        if self.headers.get("Host") != self.host or self.headers.get("Origin") != f"http://{self.host}":
            return self.send_error(403)
        if self.path not in ("/run", "/hint"):
            return self.send_error(404)
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 32768 or self.headers.get_content_type() != "application/json":
                raise ValueError()
            job = json.loads(self.rfile.read(size))
            if self.path == "/run":
                result = run(self.server.runner, job["source"], job["tokens"], job["alpha"],
                             job.get("transfer") is True, job.get("assertions", ""))
                with self.server.executions_lock:
                    self.server.executions[result["execution_id"]] = result["observation"]
                    if len(self.server.executions) > 64:
                        self.server.executions.popitem(last=False)
            else:
                used = job.get("used", [])
                if type(used) is not list or len(used) > 2 or any(type(item) is not str for item in used):
                    raise ValueError()
                with self.server.executions_lock:
                    observation = self.server.executions[job["execution_id"]]
                result = intervene("P03", observation, used, "aide", SimulatedAlbert())
            self.send_content(json.dumps(result, allow_nan=False).encode(), "application/json")
        except (ValueError, OSError, TypeError, KeyError, subprocess.SubprocessError):
            self.send_content(b'{"error":"Execution ou demande indisponible."}', "application/json", 422)


def create_server(root, image, port):
    check_reference(root)
    runner = Runner(image)
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    server.root = root
    server.document = html(root)
    server.runner = runner
    server.executions = OrderedDict()
    server.executions_lock = Lock()
    return server


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path)
    parser.add_argument("--image", required=True)
    parser.add_argument("--port", type=int, default=8766)
    args = parser.parse_args()
    with create_server(args.reference, args.image, args.port) as server:
        print(f"http://127.0.0.1:{server.server_port}/", flush=True)
        server.serve_forever()


if __name__ == "__main__":
    main()
