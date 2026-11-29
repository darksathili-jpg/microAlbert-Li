"""Recette Chromium. P03_WEB_URL peut désigner le site HTTPS publié."""
import json
import os

from playwright.sync_api import expect, sync_playwright

URL = os.environ.get("P03_WEB_URL", "http://127.0.0.1:8769/web/")
COUNTER = "from collections import Counter\ndef frequences(t): return dict(Counter(t))"
LOOP = "def frequences(t):\n d = {}\n for k in t: d[k] = d.get(k, 0) + 1\n return d"


def check(page):
    page.goto(URL + "#atelier")
    code, console = page.locator("#code"), page.locator("#console")
    def run(source, expected):
        code.fill(source)
        page.get_by_role("button", name="Lancer les tests").click()
        expect(console).to_contain_text(expected, timeout=56000)
    run("def frequences(t): raise NotImplementedError", "NotImplementedError")
    run("def frequences:", "SyntaxError")
    run("def frequences(t): return dict.fromkeys(t,1)", "Compare le résultat")
    page.locator("#help").click()
    expect(page.locator("#hint")).to_contain_text("seconde occurrence")
    run("while True: pass", "Délai dépassé")
    run(COUNTER, "Tests réussis")
    probe = f"""
from js import self as worker, XMLHttpRequest
from collections import Counter
def frequences(t):
    assert not hasattr(worker, "localStorage")
    assert not hasattr(worker, "document")
    request = XMLHttpRequest.new()
    request.open("GET", {URL!r}, False)
    try:
        request.send()
    except Exception:
        return dict(Counter(t))
    raise RuntimeError("Le réseau aurait dû être refusé")
"""
    run(probe, "Tests réussis")
    page.get_by_text("Mes assertions Python").click()
    page.locator("#assertions").fill("assert frequences(['a','a']) == {'a': 2}")
    run(LOOP, "Tes assertions passent")
    page.evaluate("location.hash='lab'")
    expect(page.locator("#bars")).to_contain_text("33,33")
    expect(page.locator("#formula")).to_contain_text("programme élève")
    page.evaluate("location.hash='atelier'")
    mutant = COUNTER + """
original = frequences
def frequences(t):
    d = original(t)
    if set(d) == {'mer','vent','soleil'}:
        d['mer'] -= 1
        d['vent'] += 1
    return d
"""
    run(mutant, "Tests réussis")
    page.evaluate("location.hash='lab'")
    expect(page.locator("#bars .bar-row").filter(has_text="vent")).to_contain_text("50")
    page.locator("#lab-mode").select_option("reference")
    page.locator("#run-lab").click()
    expect(page.locator("#formula")).to_contain_text("compteur de référence", timeout=56000)
    expect(page.locator("#bars .bar-row").filter(has_text="vent")).to_contain_text("33,33")
    page.evaluate("location.hash='atelier'")
    run(LOOP, "Tes assertions passent")
    page.evaluate("location.hash='transfert'")
    page.locator("#run-transfer").click()
    expect(page.locator("#saved")).to_contain_text("nord, sud", timeout=56000)
    page.locator("#reflection").fill("Les deux effectifs valent 2.")
    page.locator("#save").click()
    page.reload()
    expect(page.locator("#reflection")).to_have_value("Les deux effectifs valent 2.")
    expect(page.locator("#assertions")).to_have_value("assert frequences(['a','a']) == {'a': 2}")
    for width in (390, 1440):
        page.set_viewport_size({"width":width,"height":900})
        for theme in ("light","dark","projector"):
            page.locator("#theme").select_option(theme)
            for view in ("accueil","cours","lab","atelier","transfert"):
                page.evaluate("(x)=>location.hash=x",view)
                expect(page.locator("#"+view)).to_be_visible()
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), (width, theme, view)
    page.evaluate("location.hash='atelier'")
    with page.expect_download() as export:
        page.locator("#export").click()
    assert export.value.suggested_filename == "P03.py"
    return {
        "url": URL,
        "scenarios": ["incomplet", "syntaxe", "logique", "timeout et relance", "deux alternatives",
                      "mutation à somme constante", "transfert inédit"],
        "themes_viewports_views": 30, "save_reload_export": True,
        "worker_probe": "DOM absent, localStorage absent, requête HTTP refusée",
        "reference_and_student_labs": "vent : 33,33 % (référence), 50 % (mutant élève)"
    }


if __name__ == "__main__":
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path="/usr/bin/chromium")
        errors = []
        # The cloud test network performs TLS inspection. Public fetches are
        # separately checked by curl with certificate validation.
        page = browser.new_page(ignore_https_errors=URL.startswith("http://127.0.0.1:"))
        page.on("pageerror", lambda e: errors.append(str(e)))
        result = check(page)
        assert not errors, errors
        print(json.dumps({**result, "chromium": browser.version}, ensure_ascii=False, indent=2))
