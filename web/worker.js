"use strict";
let python, execute;
const index = "https://cdn.jsdelivr.net/pyodide/v0.27.7/full/";
const send = self.postMessage.bind(self);
self.onmessage = async ({data}) => {
  try {
    if (data.type === "init") {
      const originalFetch = self.fetch.bind(self);
      const originalImport = self.importScripts.bind(self);
      const files = new Map(Object.entries(data.files).filter(([name]) => !name.startsWith("/")));
      const local = (url) => files.get(String(url?.url || url).replace(index, ""));
      self.fetch = (url, ...args) => {
        const bytes = local(url);
        return bytes ? Promise.resolve(new Response(bytes, {headers:{"Content-Type":String(url).endsWith(".wasm") ? "application/wasm" : "application/octet-stream"}})) : originalFetch(url, ...args);
      };
      self.importScripts = (...urls) => originalImport(...urls.map(url => {
        const bytes = local(url);
        return bytes ? URL.createObjectURL(new Blob([bytes], {type:"text/javascript"})) : url;
      }));
      importScripts(index + "pyodide.js");
      python = await loadPyodide({indexURL:index, stdout:() => {}, stderr:() => {},
                                  lockFileURL:index + "pyodide-lock.json"});
      python.FS.mkdir("/microalbert");
      for (const [name, bytes] of Object.entries(data.files)) {
        if (name.startsWith("/")) python.FS.writeFile(name, new Uint8Array(bytes));
      }
      python.runPython("import sys\nsys.path.insert(0, '/')\nfrom browser_engine import execute");
      execute = python.globals.get("execute");
      send({type:"ready"});
      return;
    }
    const output = execute(JSON.stringify(data.job));
    if (output.length > 32768) throw Error("Sortie trop longue");
    send({type:"result", result:JSON.parse(output)});
  } catch (error) {
    send({type:"failure", message:String(error).slice(0,240)});
  }
};
