"use strict";
window.addEventListener("message", (event) => {
  if (event.source !== parent || event.data?.type !== "init" || event.ports.length !== 1) return;
  const port = event.ports[0];
  const worker = new Worker(URL.createObjectURL(new Blob([event.data.worker], {type:"text/javascript"})));
  let timer;
  worker.onmessage = ({data}) => {
    if (!["ready", "failure", "result"].includes(data?.type)) return;
    if (JSON.stringify(data).length > 33000) {
      worker.terminate();
      port.postMessage({type:"failure", message:"Sortie trop longue."});
      return;
    }
    clearTimeout(timer);
    port.postMessage(data);
  };
  worker.onerror = () => port.postMessage({type:"failure"});
  port.onmessage = (message) => {
    timer = setTimeout(() => {
      worker.terminate();
      port.postMessage({type:"failure", message:"Délai dépassé. Exécution arrêtée, tu peux relancer."});
    }, 2450);
    worker.postMessage(message.data);
  };
  worker.postMessage({type:"init", files:event.data.files});
}, {once:true});
