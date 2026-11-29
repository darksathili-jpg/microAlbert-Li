"use strict";
const $ = id => document.getElementById(id);
const views = ["accueil", "cours", "lab", "atelier", "transfert"];
function route() {
  const name = location.hash.slice(1);
  if (name === "main") return;
  const current = views.includes(name) ? name : "accueil";
  for (const view of views) $(view).hidden = view !== current;
  document.querySelectorAll("nav a").forEach(a => {
    if (a.hash === "#" + current) a.setAttribute("aria-current", "page");
    else a.removeAttribute("aria-current");
  });
  window.scrollTo(0, 0);
}
window.addEventListener("hashchange", route);
route();
const initial = ["mer", "vent", "mer", "soleil", "vent", "mer"];
let sourceBeforeDefect = null;
let revision = 0, observation = null, executionId = null, history = [], busy = false;
function reset() {
  revision++;
  observation = null; executionId = null; history = [];
  $("console").textContent = "Aucun test exécuté sur cette version.";
  $("hint").textContent = "Que prévois-tu pour un tableau vide ?";
  $("help").disabled = false;
  $("bars").replaceChildren();
  $("counts").textContent = "";
  $("tokens").replaceChildren();
  $("formula").textContent = "";
  $("total").textContent = "—";
  $("distinct").textContent = "—";
  $("error").textContent = "";
  $("saved").textContent = "";
}
function source() { return $("code").value; }
async function execute(transfer, fromLab = false) {
  if (busy) return;
  busy = true;
  reset();
  const current = revision;
  try {
    const corpus = JSON.parse($("corpus").value);
    const mode = fromLab ? $("lab-mode").value : "student";
    $("console").textContent = "Exécution Python en cours…";
    const result = await executePython({source:source(), tokens:corpus,
      alpha:Number($("alpha").value), assertions:$("assertions").value, transfer, mode}, text => {
      if (current === revision) $(fromLab ? "error" : "console").textContent = text;
    });
    if (current !== revision) return;
    $("error").textContent = "";
    if (result.mode === "student") {
      if (!fromLab && !transfer) $("lab-mode").value = "student";
      observation = result.observation; executionId = result.execution_id; history = [];
    }
    if (result.mode === "student") {
    $("help").disabled = false;
    $("console").textContent = result.error ? "Erreur Python : " + result.error :
      result.tests.map((ok, i) => (ok ? "✓ " : "✗ ") +
        ["Tableau vide", "Répétition non consécutive", "Tous identiques", "Chaîne vide", "Accents et casse"][i]).join("\n") +
      (observation === "PASS" ? "\nTests réussis. Justification à vérifier." : "\nCompare le résultat au contrat.");
    if (result.assertions_eleve) $("console").textContent += result.assertions_eleve === "PASS" ?
      "\nTes assertions passent." : "\nUne de tes assertions échoue.";
    }
    if (transfer) {
      $("saved").textContent = result.error ? "Erreur Python : " + result.error :
        "Maxima calculés : " + result.maxima.join(", ") + ". Justifie les ex æquo.";
      return;
    }
    if (result.error) {
      if (fromLab) $("error").textContent = "Erreur Python : " + result.error;
      return;
    }
    $("tokens").replaceChildren(...corpus.map(token => {
      const chip = document.createElement("span"); chip.textContent = JSON.stringify(token); return chip;
    }));
    $("counts").textContent = JSON.stringify(result.effectifs, null, 2);
    $("total").textContent = transfer ? "5" : corpus.length;
    $("distinct").textContent = Object.keys(result.effectifs).length;
    $("bars").replaceChildren();
    for (const [token, p] of Object.entries(result.distribution || {})) {
      const row = document.createElement("div"); row.className = "bar-row";
      const label = document.createElement("span"); label.textContent = token;
      const track = document.createElement("div"); track.className = "track";
      const fill = document.createElement("i"); fill.className = "fill"; fill.style.width = (p * 100) + "%";
      const value = document.createElement("b"); value.textContent = new Intl.NumberFormat("fr", {style:"percent",maximumFractionDigits:2}).format(p);
      track.append(fill); row.append(label, track, value); $("bars").append(row);
    }
    const origin = result.mode === "reference" ? "Python · compteur de référence" : "Python · programme élève";
    $("formula").textContent = origin + (result.distribution ? " · Distribution calculée." :
      " · Distribution indisponible pour ce corpus ou ces effectifs.");
  } catch (error) {
    if (current === revision) {
      reset();
      $("console").textContent = error.message;
      $("error").textContent = error.message;
      if (transfer) $("saved").textContent = error.message;
    }
  } finally { busy = false; }
}
document.querySelectorAll(".run-python").forEach(button => button.onclick = () => execute(false));
$("run-lab").onclick = () => execute(false, true);
$("run-transfer").onclick = () => execute(true);
$("code").addEventListener("input", () => {
  try { localStorage.setItem("microalbert-p03-code", source()); } catch {}
});
for (const name of ["code", "corpus", "alpha", "assertions", "lab-mode"]) $(name).addEventListener("input", reset);
$("theme").onchange = event => document.body.dataset.theme = event.target.value;
$("add").onclick = () => {
  try { const tokens = JSON.parse($("corpus").value); tokens.push("mer"); $("corpus").value = JSON.stringify(tokens); reset(); }
  catch { $("error").textContent = "Corrige le tableau avant d’ajouter un token."; }
};
$("reset").onclick = () => { $("corpus").value = JSON.stringify(initial); $("alpha").value = "0"; reset(); };
$("download").onclick = () => {
  if (sourceBeforeDefect !== null) {
    $("code").value = sourceBeforeDefect;
    sourceBeforeDefect = null;
    $("download").textContent = "Charger le défaut";
    reset();
    return;
  }
  sourceBeforeDefect = source();
  $("download").textContent = "Revenir à mon programme";
  $("code").value = "def frequences(tokens):\n    resultat = {}\n    for token in tokens:\n        resultat[token] = 1\n    return resultat\n"; reset();
};
const questions = {
  FAIL:["Quel effectif est obtenu à la seconde occurrence ?", "Quel cas minimal distingue les deux résultats ?"],
  PASS:["Que représentent les clés et les valeurs ?", "Comment expliquer deux maxima ex æquo ?"],
  ERROR:["Quel type d’erreur Python est affiché ?", "Ta fonction porte-t-elle le nom attendu ?"]
};
$("help").onclick = () => {
  if (!observation) { $("hint").textContent = "Prévois le résultat, puis lance les tests."; return; }
  const choice = questions[observation]?.[history.length];
  if (!choice) { $("blocked").click(); return; }
  history.push(choice);
  $("hint").textContent = choice;
};
$("blocked").onclick = () => {
  $("hint").textContent = "Secours hors ligne : reprends [a, b, a] sur papier et demande un regard à ton enseignant.";
  $("help").disabled = true;
};
$("save").onclick = () => {
  try { localStorage.setItem("microalbert-p03-reflection", $("reflection").value); $("saved").textContent = "Justification conservée dans ce navigateur."; }
  catch { $("saved").textContent = "Stockage indisponible."; }
};
try {
  $("reflection").value = localStorage.getItem("microalbert-p03-reflection") || "";
  $("code").value = localStorage.getItem("microalbert-p03-code") ?? source();
} catch {}
reset();

$("assertions").addEventListener("input", () => {
  try { localStorage.setItem("microalbert-p03-tests", $("assertions").value); } catch {}
});
try { $("assertions").value = localStorage.getItem("microalbert-p03-tests") || ""; } catch {}
$("export").onclick = () => {
  const reflection = $("reflection").value.split("\n").map(line => "# " + line).join("\n");
  const file = new Blob([source(), "\n\n", $("assertions").value, "\n\n", reflection, "\n"], {type:"text/x-python"});
  const url = URL.createObjectURL(file);
  const link = document.createElement("a"); link.href = url; link.download = "P03.py"; link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
};
