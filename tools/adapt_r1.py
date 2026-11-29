"""Adaptation minimale du HTML R1 et copie exacte de son CSS."""
import argparse
import re
import shutil
from pathlib import Path


def build(root, output, private):
    output.mkdir(parents=True, exist_ok=True)
    source = root / "prototype"
    page = (source / "index.html").read_text()
    def replace(old, new, count=1):
        nonlocal page
        if page.count(old) != count:
            raise ValueError(f"Référence R1 inattendue : {old}")
        page = page.replace(old, new)
    replace('<script defer src="app.js"></script>',
            '<meta http-equiv="Content-Security-Policy" content="default-src \'self\'; script-src \'self\'; '
            "connect-src 'self' https://cdn.jsdelivr.net/pyodide/v0.27.7/full/; style-src 'self' 'unsafe-inline'; "
            'object-src \'none\'; base-uri \'none\'"><script defer src="executor.js"></script><script defer src="app.js"></script>')
    replace("P03 • prototype", "P03 • pilote")
    replace("RÉFÉRENCE DE CONCEPTION • P03", "ATELIER PYTHON • P03")
    replace("● Calculs Lab en JavaScript · Albert non connecté", "Python dans ce navigateur · Socrate local")
    replace("Modifie les données et observe les probabilités calculées en direct.",
            "Choisis le compteur de référence ou ton propre programme, puis calcule la distribution.")
    replace('<div class="actions"><button id="add">',
            '<label for="lab-mode">Compteur utilisé</label><select id="lab-mode">'
            '<option value="reference">Découverte · moteur de référence</option>'
            '<option value="student">Application · mon programme</option></select>'
            '<div class="actions"><button id="run-lab">Calculer</button><button id="add">')
    replace('id="total">6', 'id="total">—')
    replace('id="distinct">3', 'id="distinct">—')
    replace("Référence visuelle de l'atelier intégré · exécution Python désactivée dans ce prototype.",
            "Exécute ton programme, teste ses résultats et explique ton raisonnement.")
    replace('disabled title="Serveur isolé requis"', 'class="run-python"', 2)
    replace('<button id="download" class="secondary">Exporter .py</button>',
            '<button id="download" class="secondary">Charger le défaut</button>'
            '<button id="export" class="secondary">Exporter .py</button>')
    replace('<p class="fine">Les boutons désactivés représentent les actions obligatoires du futur produit local.</p>',
            '<details><summary>Mes assertions Python</summary><label for="assertions">Tes tests</label>'
            '<textarea id="assertions" rows="3" spellcheck="false"></textarea></details>')
    page, found = re.subn(r'<b>Recette visuelle : états d\'exemple</b>.*?(?=<div id="console")', '', page)
    if found != 1:
        raise ValueError("Zone de fixture R1 introuvable")
    replace("Aucun test exécuté. Sélectionne un état d'exemple.", "Aucun test exécuté sur cette version.")
    replace("Secours local · fixture", "Secours local · sans requête Albert")
    replace("<b>Contrat futur</b>", "<b>Justifier</b>")
    replace("<button id=\"save\">", '<button id="run-transfer">Tester le transfert</button><button id="save">')
    replace("Référence P03 candidate · Aucun résultat Python ou Albert certifié", "Pilote P03 · Pyodide · Socrate local")
    if private:
        (output / "assets").mkdir(exist_ok=True)
        shutil.copyfile(source / "assets/microalbert-portrait.png", output / "assets/microalbert-portrait.png")
    else:
        page, found = re.subn(r'<img src="assets/microalbert-portrait\.png" alt="[^"]*">',
                              '<span class="portrait-reserve" aria-hidden="true"></span>', page)
        if found != 2:
            raise ValueError("Emplacements du portrait R1 introuvables")
        page = page.replace('</head>', '<link rel="stylesheet" href="public.css"></head>')
    (output / "index.html").write_text(page)
    shutil.copyfile(source / "style.css", output / "style.css")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kit", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--private", action="store_true")
    args = parser.parse_args()
    build(args.kit, args.output, args.private)
