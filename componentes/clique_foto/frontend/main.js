// Ponte mínima com o Streamlit (protocolo de componentes, apiVersion 1).
function enviar(tipo, dados) {
  window.parent.postMessage(Object.assign({ isStreamlitMessage: true, type: tipo }, dados), "*");
}
const foto = document.getElementById("foto");

// A moldura (iframe) acompanha a altura real da foto na tela.
function ajustarAltura() {
  const h = Math.ceil(foto.getBoundingClientRect().height);
  if (h > 0) enviar("streamlit:setFrameHeight", { height: h });
}
new ResizeObserver(ajustarAltura).observe(foto);
foto.addEventListener("load", ajustarAltura);

// Clique: posição em pixels da foto como ela aparece na tela, mais o tamanho exibido,
// para o Python converter para a escala da foto original.
foto.addEventListener("click", (e) => {
  enviar("streamlit:setComponentValue", { value: {
    x: e.offsetX, y: e.offsetY, width: foto.clientWidth, height: foto.clientHeight, unix_time: Date.now(),
  } });
});

window.addEventListener("message", (e) => {
  if (!e.data || e.data.type !== "streamlit:render") return;
  const src = e.data.args.src;
  if (foto.getAttribute("src") !== src) foto.setAttribute("src", src);
  ajustarAltura();
});
enviar("streamlit:componentReady", { apiVersion: 1 });
