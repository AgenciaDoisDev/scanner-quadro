// Foto com os 4 cantos do quadro: tocar para marcar, arrastar para ajustar.
// A foto é carregada uma vez só; os pontos são desenhados por cima (SVG), sem recarregar a imagem.
function enviar(tipo, dados) {
  window.parent.postMessage(Object.assign({ isStreamlitMessage: true, type: tipo }, dados), "*");
}
const foto = document.getElementById("foto");
const svg = document.getElementById("camada");
let pontos = [];          // em pixels da imagem enviada (tamanho natural)
let versao = null;        // muda quando o Python troca os pontos (desfazer, limpar, foto nova)
let arrastando = -1;

function ajustarAltura() {
  const h = Math.ceil(foto.getBoundingClientRect().height);
  if (h > 0) enviar("streamlit:setFrameHeight", { height: h });
}
new ResizeObserver(() => { ajustarAltura(); desenhar(); }).observe(foto);
foto.addEventListener("load", () => { ajustarAltura(); desenhar(); });

const escala = () => (foto.naturalWidth ? foto.clientWidth / foto.naturalWidth : 1);

// mesma ordem da geometria.ordenar_cantos: sup-esq, sup-dir, inf-dir, inf-esq
function ordenados(p) {
  const s = p.map((q) => q[0] + q[1]), d = p.map((q) => q[1] - q[0]);
  const i = (arr, f) => arr.indexOf(f(...arr));
  return [p[i(s, Math.min)], p[i(d, Math.min)], p[i(s, Math.max)], p[i(d, Math.max)]];
}

function desenhar() {
  const e = escala(), w = foto.clientWidth, h = foto.clientHeight;
  svg.setAttribute("width", w); svg.setAttribute("height", h); svg.setAttribute("viewBox", `0 0 ${w} ${h}`);
  let html = "";
  if (pontos.length === 4) {
    const q = ordenados(pontos).map(([x, y]) => `${x * e},${y * e}`).join(" ");
    html += `<polygon points="${q}" fill="rgba(255,75,75,0.12)" stroke="#FF4B4B" stroke-width="3" stroke-linejoin="round"/>`;
  } else if (pontos.length > 1) {
    html += `<polyline points="${pontos.map(([x, y]) => `${x * e},${y * e}`).join(" ")}" fill="none" stroke="#FF4B4B" stroke-width="2" stroke-dasharray="6 5"/>`;
  }
  pontos.forEach(([x, y], k) => {
    html += `<g class="alca" data-k="${k}"><circle cx="${x * e}" cy="${y * e}" r="22" fill="transparent"/>`
          + `<circle cx="${x * e}" cy="${y * e}" r="${k === arrastando ? 11 : 9}" fill="#FF4B4B" stroke="#fff" stroke-width="3"/></g>`;
  });
  svg.innerHTML = html;
}

function posicao(ev) {  // ponto do evento em pixels da imagem enviada
  const r = foto.getBoundingClientRect(), e = escala();
  const x = Math.min(Math.max(ev.clientX - r.left, 0), r.width), y = Math.min(Math.max(ev.clientY - r.top, 0), r.height);
  return [x / e, y / e];
}

function publicar() {
  enviar("streamlit:setComponentValue", { value: { pontos: pontos.map(([x, y]) => [Math.round(x), Math.round(y)]), versao: versao } });
}

svg.addEventListener("pointerdown", (ev) => {
  const alca = ev.target.closest(".alca");
  if (alca) {                                   // começou a arrastar um canto
    arrastando = Number(alca.dataset.k);
    svg.setPointerCapture(ev.pointerId);
    ev.preventDefault();
  } else if (pontos.length < 4) {               // marcou um canto novo
    pontos.push(posicao(ev));
    desenhar(); publicar();
  }
});
svg.addEventListener("pointermove", (ev) => {
  if (arrastando < 0) return;
  pontos[arrastando] = posicao(ev);
  desenhar();
});
const soltar = () => {
  if (arrastando < 0) return;
  arrastando = -1; desenhar(); publicar();
};
svg.addEventListener("pointerup", soltar);
svg.addEventListener("pointercancel", soltar);

window.addEventListener("message", (ev) => {
  if (!ev.data || ev.data.type !== "streamlit:render") return;
  const a = ev.data.args;
  if (foto.getAttribute("src") !== a.src) foto.setAttribute("src", a.src);   // só troca se a foto mudou
  if (a.versao !== versao) { versao = a.versao; pontos = a.pontos.map((p) => [p[0], p[1]]); }
  desenhar(); ajustarAltura();
});
enviar("streamlit:componentReady", { apiVersion: 1 });
