"use strict";
const config = {
  P03: {level:"Première NSI", title:"La puissance des fréquences", brief:"Du dictionnaire d’effectifs aux probabilités d’un unigramme.", name:"frequences", arg:"tokens", tasks:["Prévois le dictionnaire pour mer, vent, mer.", "Programme une fonction qui compte toutes les occurrences.", "Teste la liste vide et une répétition non consécutive.", "Explique le résultat sur un corpus inédit et les ex æquo."]},
  T04: {level:"Terminale NSI", title:"Le secret de l’attention", brief:"Programme le masque puis mesure l’effet d’un token futur sur le préfixe.", name:"masque_causal", arg:"taille", tasks:["Dessine le masque pour trois positions, requêtes en ligne.", "Rends un tableau carré de booléens. Rejette une taille invalide.", "Teste 0, 1 et 4, puis compare avec un masque tout autorisé.", "Justifie les poids futurs nuls et vérifie les logits du préfixe."]}
};
const hints = {
  P03: {PASS:["Que représentent les clés et les valeurs ?", "Comment tester les maxima ex æquo ?"], FAIL:["Que vaut l’effectif après la deuxième occurrence ?", "Que se passe-t-il avec une liste vide ?"], ERROR:["Quelle ligne Thonny signale-t-il ?", "Le fichier définit-il la fonction attendue ?"]},
  T04: {PASS:["Pourquoi les premiers logits restent-ils égaux ?", "Que montrent les poids au-dessus de la diagonale ?"], FAIL:["Quelles clés la première requête peut-elle voir ?", "Que montre le masque pour une seule position ?"], ERROR:["Chaque requête a-t-elle une ligne ?", "Quelle ligne Thonny signale-t-il ?"]}
};
const el = id => document.getElementById(id);
const set = (id, text) => { el(id).textContent = text; };
const exit = "Reprends le cas minimal sur papier, puis demande un regard à l’enseignant.";
let mission, report, used = new Set();
const drafts = new Map();
function albertCommand() {
  const history = [...used].filter(id => /^(P03|T04)\.(PASS|FAIL|ERROR)\.[01]$/.test(id));
  set("albert-command", `python -m microalbert.albert_studio ${mission}.json socrate.json --simulation`
      + history.map(id => " --used " + id).join(""));
}
function reset() {
  report = null;
  used = new Set();
  albertCommand();
  el("output").replaceChildren();
  el("details").hidden = true;
  el("report").value = "";
  el("intervention").value = "";
  set("status", "Rapport attendu pour cette version.");
  set("mode", "Secours hors ligne");
  set("question", "Quelle sortie prévois-tu avant le premier test ?");
}
function openMission() {
  mission = location.hash === "#T04" ? "T04" : "P03";
  const scene = config[mission];
  for (const key of ["level", "title", "brief"]) set(key, scene[key]);
  el("tasks").replaceChildren(...scene.tasks.map(task => {
    const li = document.createElement("li"); li.textContent = task; return li;
  }));
  document.querySelectorAll("nav a").forEach(link => {
    if (link.hash === "#" + mission) link.setAttribute("aria-current", "page");
    else link.removeAttribute("aria-current");
  });
  el("draft").value = drafts.get(mission) ?? `def ${scene.name}(${scene.arg}):\n    raise NotImplementedError\n`;
  set("command", `python -m microalbert.studio ${mission} ${mission}.py ${mission}.json`);
  albertCommand();
  reset();
}
async function readFile(input) {
  const file = input.files[0];
  if (!file || file.size > 262144) throw Error("Choisir un fichier JSON de moins de 256 Kio.");
  return JSON.parse(await file.text());
}
function table(rows, caption) {
  const target = document.createElement("table");
  if (caption) target.createCaption().textContent = caption;
  rows.forEach((row, i) => {
    const tr = target.insertRow();
    row.forEach(value => {
      const cell = document.createElement(i ? "td" : "th");
      cell.textContent = value; if (!i) cell.scope = "col"; tr.append(cell);
    });
  });
  el("output").append(target);
}
el("report").addEventListener("change", async () => {
  const active = mission;
  try {
    const data = await readFile(el("report"));
    if (active !== mission || data.schema !== 1 || data.mission !== mission ||
        !["PASS","FAIL","ERROR"].includes(data.observation) || !/^[a-f0-9]{64}$/.test(data.source_sha256)) throw Error("Rapport incompatible.");
    const digest = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(el("draft").value));
    const draftHash = Array.from(new Uint8Array(digest), byte => byte.toString(16).padStart(2,"0")).join("");
    if (active !== mission || draftHash !== data.source_sha256) throw Error("Le rapport correspond à une autre version du code. Copie ici le fichier exact ou relance le test.");
    report = data;
    used.clear();
    albertCommand();
    el("output").replaceChildren();
    el("details").hidden = true;
    set("mode", "Secours hors ligne");
    set("question", "Que peux-tu expliquer à partir de ce résultat ?");
    set("status", {PASS:"Tests réussis. Justification à vérifier.", FAIL:"Une assertion a échoué.", ERROR:"Exécution en erreur."}[data.observation]);
    if (!data.model) {
      set("output", "Aucune sortie exploitable du moteur pour ce programme.");
      return;
    }
    if (mission === "P03") {
      table([["Token", "Effectif", "Probabilité"], ...Object.entries(data.model.probabilites).map(([token, probability]) =>
        [token, data.model.effectifs[token] || 0, Number(probability).toFixed(3)])]);
    } else {
      table([["Préfixe", "Logits du préfixe", "Têtes"], [data.model.prefix_length, data.model.prefix_equal ? "Égaux" : "Différents", data.model.configuration.h]]);
      const weights = data.model.runs[0]["block.0.weights"][0][0];
      table([["Requête", ...weights.map((_, i) => "Clé " + i)],
        ...weights.map((row, i) => [i, ...row.map(weight => Number(weight).toFixed(3))])],
        "Poids d’attention, tête 0, entrée avant modification");
    }
    el("details").hidden = false;
    set("trace", JSON.stringify(data.model, null, 2));
  } catch (error) { reset(); set("status", error.message); }
});
el("intervention").addEventListener("change", async () => {
  try {
    const data = await readFile(el("intervention"));
    if (!report || data.mission !== mission || data.source_sha256 !== report.source_sha256 || typeof data.text !== "string") throw Error();
    if (data.id && used.has(data.id)) { set("question", exit); return; }
    if (data.id) used.add(data.id);
    albertCommand();
    set("mode", data.mode + (data.model ? " · " + data.model : ""));
    set("question", data.text);
  } catch { set("question", "Intervention incompatible avec le rapport courant."); }
});
el("theme").addEventListener("change", event => { document.body.dataset.theme = event.target.value; });
el("draft").addEventListener("input", () => { drafts.set(mission, el("draft").value); reset(); });
el("hint").addEventListener("click", () => {
  set("mode", "Secours hors ligne");
  if (!report) { set("question", "Quel résultat attends-tu sur le plus petit exemple ? Exécute ensuite les tests."); return; }
  const group = hints[mission][report.observation];
  const index = group.findIndex((_, i) => !used.has(`${mission}.${report.observation}.${i}`));
  if (index < 0) { set("question", exit); return; }
  used.add(`${mission}.${report.observation}.${index}`);
  set("question", group[index]);
  albertCommand();
});
el("solution").addEventListener("click", () => {
  set("mode", "Remédiation locale");
  set("question", "Quel test te permettrait de vérifier ta prochaine hypothèse ? " + exit);
});
el("blocked").addEventListener("click", () => { set("mode", "Remédiation locale"); set("question", exit); });
el("download").addEventListener("click", () => {
  const url = URL.createObjectURL(new Blob([el("draft").value], {type:"text/x-python"}));
  const link = document.createElement("a"); link.href = url; link.download = mission + ".py";
  link.click(); setTimeout(() => URL.revokeObjectURL(url), 1000);
});
window.addEventListener("hashchange", openMission);
openMission();
