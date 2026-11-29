"use strict";
const $ = id => document.getElementById(id);
const views = ["accueil", "cours", "lab", "atelier", "transfert"];
function route() {
  const name = location.hash.slice(1);
  const current = views.includes(name) ? name : "accueil";
  for (const view of views) $(view).hidden = view !== current;
  document.querySelectorAll("nav a").forEach(a => {
    if (a.hash === "#" + current) a.setAttribute("aria-current", "page");
    else a.removeAttribute("aria-current");
  });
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
  $("formula").textContent = "";
  $("total").textContent = "—";
  $("distinct").textContent = "—";
  $("error").textContent = "";
  $("saved").textContent = "";
}
async function post(url, data) {
  const response = await fetch(url, {method:"POST", headers:{"Content-Type":"application/json"}, body:JSON.stringify(data)});
  const result = await response.json();
  if (!response.ok) throw Error(result.error);
  return result;
}
function source() { return $("code").value; }
async function execute(transfer) {
  if (busy) return;
  busy = true;
  reset();
  const current = revision;
  try {
    const corpus = JSON.parse($("corpus").value);
    $("console").textContent = "Exécution Python en cours…";
    const result = await post("/run", {source:source(), tokens:corpus, alpha:Number($("alpha").value), assertions:$("assertions").value, transfer});
    if (current !== revision) return;
    observation = result.observation; executionId = result.execution_id; history = [];
    $("help").disabled = false;
    $("console").textContent = result.error ? "Erreur Python : " + result.error :
      result.tests.map((ok, i) => (ok ? "✓ " : "✗ ") +
        ["Tableau vide", "Répétition non consécutive", "Tous identiques", "Chaîne vide", "Accents et casse"][i]).join("\n") +
      (observation === "PASS" ? "\nTests réussis. Justification à vérifier." : "\nCompare le résultat au contrat.");
    if (result.assertions_eleve) $("console").textContent += result.assertions_eleve === "PASS" ?
      "\nTes assertions passent." : "\nUne de tes assertions échoue.";
    if (transfer) {
      $("saved").textContent = result.error ? "Erreur Python : " + result.error :
        "Maxima calculés : " + result.maxima.join(", ") + ". Justifie les ex æquo.";
      return;
    }
    if (result.error) return;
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
    $("formula").textContent = result.distribution ? "Distribution calculée par le moteur Python. Exécution " + result.execution_id :
      "Distribution indisponible pour ce corpus ou ces effectifs.";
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
$("run-lab").onclick = () => execute(false);
$("run-transfer").onclick = () => execute(true);
$("code").addEventListener("input", () => {
  try { localStorage.setItem("microalbert-p03-code", source()); } catch {}
});
for (const name of ["code", "corpus", "alpha", "assertions"]) $(name).addEventListener("input", reset);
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
$("help").onclick = async () => {
  if (!observation) { $("hint").textContent = "Prévois le résultat, puis lance les tests."; return; }
  const current = revision;
  $("help").disabled = true;
  try {
    const hint = await post("/hint", {execution_id:executionId, used:history});
    if (current !== revision) return;
    $("hint").textContent = hint.mode + (hint.model ? " · " + hint.model : "") + " — " + hint.text;
    if (hint.id) { history.push(hint.id); $("help").disabled = false; }
  } catch { if (current === revision) $("blocked").click(); }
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
