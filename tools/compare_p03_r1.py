"""Compare le produit privé aux PNG authentiques du kit, sans publier ces images."""
import argparse
import io
import json
from pathlib import Path

from PIL import Image, ImageChops
from playwright.sync_api import expect, sync_playwright

STATES = [
    ("accueil-clair", "accueil", "light", "idle", 1440, 900),
    ("cours-clair", "cours", "light", "idle", 1440, 900),
    ("lab-clair", "lab", "light", "reference", 1440, 900),
    ("atelier-clair", "atelier", "light", "idle", 1440, 900),
    ("atelier-echec-clair", "atelier", "light", "fail", 1440, 900),
    ("atelier-sombre", "atelier", "dark", "pass", 1440, 900),
    ("atelier-projecteur", "atelier", "projector", "pass", 1440, 900),
    ("transfert-clair", "transfert", "light", "idle", 1440, 900),
    ("accueil-mobile", "accueil", "light", "idle", 390, 844),
]
ALL = "def frequences(tokens):\n    return {token: tokens.count(token) for token in tokens}"


def measure(baseline, screenshot, width, height):
    expected = Image.open(baseline).convert("RGB")
    actual = Image.open(io.BytesIO(screenshot)).convert("RGB")
    # The top navigation is unmodified in the product. Fix the common slice
    # before comparison. The mobile row can wrap, so compare the first 40 px.
    band = (0, 0, width, 40)
    def ratio(left, right):
        difference = ImageChops.difference(left, right)
        return sum(pixel != (0, 0, 0) for pixel in difference.get_flattened_data()) / (left.width * left.height)
    return {
        "reference_png": list(expected.size), "produit_png": list(actual.size),
        "viewport": [width, height],
        "difference_bandeau_stable": ratio(expected.crop(band), actual.crop(band)),
        "difference_image_entiere": ratio(expected, actual) if expected.size == actual.size else None,
    }


def compare(base, kit, variant, out):
    out.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path="/usr/bin/chromium")
        page = browser.new_page(ignore_https_errors=True, device_scale_factor=1)
        page.route("**/web/index.html", lambda route: route.fulfill(path=variant / "index.html"))
        page.route("**/web/assets/microalbert-portrait.png",
                   lambda route: route.fulfill(path=variant / "assets/microalbert-portrait.png"))
        results = []
        for name, view, theme, state, width, height in STATES:
            page.set_viewport_size({"width":width, "height":height})
            page.goto(base + "index.html#" + view)
            page.evaluate("localStorage.clear()")
            page.reload()
            expect(page.locator("#" + view)).to_be_visible()
            page.locator("#theme").select_option(theme)
            if state in ("fail", "pass"):
                if state == "fail":
                    page.locator("#download").click()
                else:
                    page.locator("#code").fill(ALL)
                page.get_by_role("button", name="Lancer les tests").click()
                expect(page.locator("#console")).to_contain_text(
                    "Tests réussis" if state == "pass" else "Compare le résultat", timeout=55000)
                page.evaluate("document.activeElement.blur()")
            if state == "reference":
                page.locator("#run-lab").click()
                expect(page.locator("#formula")).to_contain_text("compteur de référence", timeout=55000)
                expect(page.locator("#bars")).to_contain_text("33,33")
                page.evaluate("document.activeElement.blur()")
            data = page.screenshot(path=out / (name + ".png"), full_page=True, animations="disabled")
            results.append({"etat": name, "source": state, **measure(kit / "maquettes" / (name + ".png"), data, width, height)})
        return {"chromium": browser.version, "chromium_reference": "144.0.7559.96",
                "dpr": 1, "seuil_bandeau_stable": .01,
                "zone_stable": "40 px supérieurs du bandeau de navigation",
                "zones_dynamiques": ["statut de service", "sélecteur Lab", "tests et assertions",
                                      "mode Socrate", "action de transfert", "pied de page"],
                "resultats": results}


if __name__ == "__main__":
    args = argparse.ArgumentParser(description=__doc__)
    for key in ("kit", "variant", "out"):
        args.add_argument(key, type=Path)
    args.add_argument("--base", default="http://127.0.0.1:8769/web/")
    a = args.parse_args()
    print(json.dumps(compare(a.base, a.kit, a.variant, a.out), ensure_ascii=False, indent=2))
