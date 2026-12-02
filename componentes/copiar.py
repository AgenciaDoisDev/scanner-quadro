"""Botão "Copiar" que põe um texto na área de transferência com um clique."""
import html
import json

import streamlit.components.v1 as components


def botao_copiar(texto, rotulo="Copiar resumo", altura=44):
    """Mostra um botão que copia `texto`. Tenta a Clipboard API e, se o navegador bloquear
    (o botão fica dentro de um iframe), usa o método antigo com execCommand("copy")."""
    pagina = f"""
<style>
  html, body {{ margin: 0; background: transparent; font-family: "Source Sans Pro", -apple-system, Arial, sans-serif; }}
  button {{
    width: 100%; height: {altura - 4}px; border-radius: 8px; cursor: pointer; font-size: 15px;
    border: 1px solid #FF4B4B; background: transparent; color: #FF4B4B; font-weight: 600;
    display: flex; align-items: center; justify-content: center; gap: 8px;
  }}
  button:hover {{ background: rgba(255, 75, 75, .1); }}
  button.ok {{ border-color: #21C354; color: #21C354; }}
  svg {{ width: 18px; height: 18px; fill: currentColor; }}
</style>
<button id="b" type="button">
  <svg viewBox="0 0 24 24"><path d="M16 1H4a2 2 0 0 0-2 2v14h2V3h12V1zm3 4H8a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h11a2 2 0 0 0 2-2V7a2 2 0 0 0-2-2zm0 16H8V7h11v14z"/></svg>
  <span id="t">{html.escape(rotulo)}</span>
</button>
<script>
  const texto = {json.dumps(texto)};
  const b = document.getElementById("b"), t = document.getElementById("t");
  function antigo() {{
    const a = document.createElement("textarea");
    a.value = texto; a.style.position = "fixed"; a.style.opacity = "0";
    document.body.appendChild(a); a.focus(); a.select();
    let ok = false; try {{ ok = document.execCommand("copy"); }} catch (e) {{}}
    document.body.removeChild(a); return ok;
  }}
  b.addEventListener("click", async () => {{
    let ok = false;
    try {{ await navigator.clipboard.writeText(texto); ok = true; }} catch (e) {{ ok = antigo(); }}
    t.textContent = ok ? "Copiado!" : "Não deu para copiar";
    b.classList.toggle("ok", ok);
    setTimeout(() => {{ t.textContent = {json.dumps(rotulo)}; b.classList.remove("ok"); }}, 2000);
  }});
</script>"""
    components.html(pagina, height=altura)
