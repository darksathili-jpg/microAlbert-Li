"use strict";
const indexURL = "https://cdn.jsdelivr.net/pyodide/v0.27.7/full/";
const runtimeFiles = {
  "pyodide-lock.json": "9c45b916001a750f4102fc287494f3eab215909c7535c626a20db80fd6333e2c",
  "pyodide.asm.js": "6b4c90de5b7172873f04f21884d0e9d2274e305fe32116558fe3e4fbe3618d51",
  "pyodide.asm.wasm": "a50dd1843f805a0b7c45b61037ee0d7b26dfe85efe0e18ef95a34ad24e401f5f",
  "pyodide.js": "b4cb23a53aba19c221659b9fb40a2f18281d685691dc06647fb0afd0681baf98",
  "python_stdlib.zip": "16611534726e5d8ac2bd8f926410b2dcb8d6f49aa24913463533b457a2115c16"
};
const sourceFiles = {
  "/microalbert/__init__.py":"../microalbert/__init__.py",
  "/microalbert/baselines.py":"../microalbert/baselines.py",
  "/microalbert/p03_isolation.py":"../microalbert/p03_isolation.py",
  "/browser_engine.py":"browser_engine.py"
};
let assets;
async function bytes(url) {
  const response = await fetch(url, {credentials:"omit", signal:AbortSignal.timeout(25000)});
  if (!response.ok) throw Error("Ressource indisponible : " + response.status);
  return response.arrayBuffer();
}
function loadAssets() {
  if (!assets) assets = Promise.all([
    ...Object.entries(runtimeFiles).map(async ([name, expected]) => {
      const data = await bytes(indexURL + name);
      const hash = new Uint8Array(await crypto.subtle.digest("SHA-256", data));
      const actual = Array.from(hash, byte => byte.toString(16).padStart(2,"0")).join("");
      if (actual !== expected) throw Error("Intégrité de Pyodide non vérifiée.");
      return [name,data];
    }),
    ...Object.entries(sourceFiles).map(([name,url]) => bytes(url).then(data => [name,data])),
    bytes("worker.js").then(data => ["worker", new TextDecoder().decode(data)])
  ]).then(Object.fromEntries).catch(error => { assets = null; throw error; });
  return assets;
}
async function executePython(job, status) {
  const {worker, ...files} = await loadAssets();
  status("Initialisation de Python…");
  return new Promise((resolve, reject) => {
    const frame = document.createElement("iframe");
    frame.sandbox = "allow-scripts";
    frame.hidden = true;
    frame.src = "sandbox.html";
    const channel = new MessageChannel();
    let stage = "initialisation";
    let timer = setTimeout(() => finish(Error("Chargement Python trop long.")), 25000);
    function finish(error, result) {
      clearTimeout(timer);
      frame.remove();
      channel.port1.close();
      if (error) reject(error); else resolve(result);
    }
    frame.onload = () => frame.contentWindow.postMessage({type:"init", worker, files}, "*", [channel.port2]);
    channel.port1.onmessage = ({data}) => {
      if (data?.type === "ready" && stage === "initialisation") {
        clearTimeout(timer);
        stage = "execution";
        status("Exécution Python…");
        timer = setTimeout(() => finish(Error("Délai dépassé. Exécution arrêtée, tu peux corriger et relancer.")), 2500);
        channel.port1.postMessage({type:"run", job});
      } else if (data?.type === "result" && stage === "execution") {
        finish(null,data.result);
      } else if (data?.type === "failure") {
        finish(Error(data.message || "Exécution Python indisponible."));
      }
    };
    document.body.append(frame);
  });
}
