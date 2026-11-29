"""Recette Playwright du serveur et comparaison candidate R1."""
import json
import os
from pathlib import Path
from threading import Thread

from PIL import Image, ImageChops
from playwright.sync_api import sync_playwright

from microalbert.p03_server import create_server

REFERENCE = Path(os.environ["P03_REFERENCE"])
OUT = Path(os.environ["P03_CAPTURES"])
CORRECT = "def frequences(tokens):\n return {token:tokens.count(token) for token in tokens}"
OUT.mkdir(parents=True, exist_ok=True)


def check(page):
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.locator("a[href='#atelier']").first.click()
    page.locator("#download").click()
    page.get_by_role("button", name="Lancer les tests").click()
    page.get_by_text("Compare le résultat au contrat.", exact=False).wait_for()
    page.locator("#help").click()
    page.get_by_text("Albert simulé", exact=False).last.wait_for()
    page.screenshot(path=str(OUT / "atelier-echec-clair.png"), full_page=True)
    page.locator("#code").fill(CORRECT)
    page.get_by_text("Aucun test exécuté sur cette version.").wait_for()
    page.get_by_text("Mes assertions Python").click()
    page.locator("#assertions").fill("assert frequences(['a', 'a']) == {'a': 2}")
    page.get_by_role("button", name="Lancer les tests").click()
    page.get_by_text("Tests réussis.", exact=False).wait_for()
    page.get_by_text("Tes assertions passent.", exact=False).wait_for()
    for theme in ("dark", "projector"):
        page.locator("#theme").select_option(theme)
        page.screenshot(path=str(OUT / f"atelier-{theme}.png"), full_page=True)
    page.locator("#theme").select_option("light")
    page.evaluate("location.hash='lab'")
    page.get_by_text("33,33", exact=False).wait_for()
    page.evaluate("location.hash='transfert'")
    page.locator("#run-transfer").click()
    page.get_by_text("Maxima calculés", exact=False).wait_for()
    page.evaluate("location.hash='lab'")
    page.locator("#lab").wait_for()
    assert not page.locator("#counts").inner_text()
    page.evaluate("location.hash='transfert'")
    page.locator("#transfert").wait_for()
    page.locator("#reflection").fill("Deux clés ont le même effectif.")
    page.locator("#save").click()
    page.reload()
    assert page.locator("#reflection").input_value() == "Deux clés ont le même effectif."
    combos = 0
    for width,height in ((1440,900),(1366,768),(1920,1080),(768,1024),(390,844)):
        page.set_viewport_size({"width":width,"height":height})
        for theme in ("light","dark","projector"):
            page.locator("#theme").select_option(theme)
            for view in ("accueil","cours","lab","atelier","transfert"):
                page.evaluate("(view) => location.hash=view", view)
                page.locator("#"+view).wait_for()
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
                combos += 1
    page.set_viewport_size({"width":1440,"height":900})
    page.locator("#theme").select_option("light")
    page.evaluate("location.hash='accueil'")
    page.locator("#accueil").wait_for()
    page.screenshot(path=str(OUT / "accueil-clair.png"), full_page=True)
    # Bandeau commun, hors changements de statut et de contenu.
    def band(path):
        with Image.open(path) as original:
            return original.convert("RGB").crop((0, 0, 1440, 55))
    diff = ImageChops.difference(band(REFERENCE/"maquettes/accueil-clair.png"),
                               band(OUT/"accueil-clair.png"))
    ratio = sum(pixel != (0,0,0) for pixel in diff.get_flattened_data()) / (1440 * 55)
    assert not errors, errors
    return {"viewport_theme_view_cases": combos, "javascript_errors": errors,
            "stable_header_pixel_difference": ratio, "target_max": .01,
            "header_comparison_pass": ratio <= .01}


if __name__ == "__main__":
    with create_server(REFERENCE, os.environ["P03_IMAGE"], 0) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with sync_playwright() as pw:
                browser = pw.chromium.launch(executable_path="/usr/bin/chromium")
                page = browser.new_page(viewport={"width":1440,"height":900})
                page.goto(f"http://127.0.0.1:{server.server_port}/")
                print(json.dumps(check(page), indent=2))
        finally:
            server.shutdown()
            thread.join()
