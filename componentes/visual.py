"""Visual do app: estilo (CSS), cabeçalho, barra de etapas e títulos de seção."""
import html
import pathlib

import streamlit as st

CSS = """
<style>
  /* largura de leitura confortável e menos espaço morto no topo */
  .block-container { padding-top: 4.6rem; padding-bottom: 4rem; max-width: 1180px; }  /* a barra do Streamlit Cloud ocupa ~3,75rem no topo */
  #MainMenu, footer, [data-testid="stDecoration"] { display: none !important; }

  /* imagens nunca passam da largura da coluna (no celular a largura em px fica maior que a tela) */
  [data-testid="stImageContainer"] { max-width: 100% !important; }
  [data-testid="stImageContainer"] img { height: auto !important; border-radius: 10px; }
  [data-testid="stCaptionContainer"] { color: #9AA0AE; }

  /* cabeçalho */
  .sq-hero { display: flex; align-items: center; gap: 18px; margin-bottom: 6px; }
  .sq-logo { width: 60px; height: 60px; flex: none; border-radius: 16px;
             box-shadow: 0 8px 26px rgba(255, 90, 75, .30); }
  .sq-logo svg { width: 100%; height: 100%; display: block; }
  .sq-titulo { font-size: 2.05rem !important; font-weight: 700; line-height: 1.1 !important; color: #F2F3F5; margin: 0 !important; }
  .sq-sub { color: #9AA0AE; font-size: .98rem; margin-top: 4px; }
  .sq-tags { display: flex; flex-wrap: wrap; gap: 8px; margin: 14px 0 6px; }
  .sq-tag { font-size: .78rem; font-weight: 600; letter-spacing: .02em; color: #C9CDD6;
            border: 1px solid #2A2E38; background: #161921; border-radius: 999px; padding: 4px 11px; }
  .sq-tag b { color: #FF4B4B; font-weight: 700; }

  /* barra de etapas */
  .sq-etapas { display: grid; grid-template-columns: repeat(4, 1fr); gap: 10px; margin: 22px 0 22px; }
  .sq-etapa { display: flex; align-items: center; gap: 10px; padding: 10px 12px; border-radius: 12px;
              border: 1px solid #2A2E38; background: #13161D; color: #7D8394; font-size: .9rem; }
  .sq-etapa .n { width: 26px; height: 26px; flex: none; border-radius: 50%; display: flex;
                 align-items: center; justify-content: center; font-weight: 700; font-size: .82rem;
                 background: #232733; color: #9AA0AE; }
  .sq-etapa.feita { color: #C9CDD6; }
  .sq-etapa.feita .n { background: #1F3A2B; color: #4ADE80; }
  .sq-etapa.atual { color: #F2F3F5; border-color: #FF4B4B; background: #1E1418; }
  .sq-etapa.atual .n { background: #FF4B4B; color: #fff; }
  @media (max-width: 640px) {
    .sq-etapas { grid-template-columns: repeat(2, 1fr); }
    .sq-titulo { font-size: 1.55rem !important; }
    .sq-numeros { grid-template-columns: repeat(2, 1fr) !important; }
    .sq-logo { width: 48px; height: 48px; }
  }

  /* título de cada seção (dentro dos cartões) */
  .sq-secao { display: flex; align-items: center; gap: 12px; margin: 2px 0 4px; }
  .sq-secao .n { width: 30px; height: 30px; flex: none; border-radius: 9px; background: #FF4B4B;
                 color: #fff; font-weight: 700; display: flex; align-items: center; justify-content: center; }
  .sq-secao h3 { margin: 0 !important; padding: 0 !important; font-size: 1.2rem !important; }
  .sq-secao-sub { color: #9AA0AE; font-size: .9rem; margin: 0 0 12px 42px; }

  /* cartões (containers com borda) */
  [data-testid="stVerticalBlockBorderWrapper"] { background: #12151C; }

  /* números do resultado */
  [data-testid="stMetric"] { background: #161921; border: 1px solid #2A2E38; border-radius: 12px; padding: 12px 14px; }
  [data-testid="stMetricLabel"] p { color: #9AA0AE !important; font-size: .82rem !important; }
  [data-testid="stMetricValue"] { font-size: 1.45rem !important; }

  /* números do resultado (grade própria: 4 por linha, 2 no celular) */
  .sq-numeros { display: grid; grid-template-columns: repeat(4, 1fr); gap: 10px; margin: 4px 0 14px; }
  .sq-num { background: #161921; border: 1px solid #2A2E38; border-radius: 12px; padding: 11px 14px; }
  .sq-num span { display: block; color: #9AA0AE; font-size: .8rem; }
  .sq-num b { display: block; color: #F2F3F5; font-size: 1.35rem; font-weight: 700; margin-top: 2px; }

  /* resumo da IA */
  .sq-ia-tag { display: inline-flex; align-items: center; gap: 6px; font-size: .75rem; font-weight: 700;
               letter-spacing: .06em; color: #0E1117; background: #FFBD45; border-radius: 999px; padding: 3px 10px; }
  .sq-tema { font-size: 1.45rem; font-weight: 700; color: #F2F3F5; margin: 10px 0 4px; line-height: 1.25; }

  .sq-conceitos { display: grid; grid-template-columns: repeat(2, 1fr); gap: 10px; margin: 4px 0 14px; }
  .sq-conceito { background: #161921; border: 1px solid #2A2E38; border-radius: 12px; padding: 10px 13px; }
  .sq-conceito b { display: block; color: #FFBD45; font-size: .95rem; margin-bottom: 2px; }
  .sq-conceito span { color: #C9CDD6; font-size: .9rem; }
  @media (max-width: 640px) { .sq-conceitos { grid-template-columns: 1fr; } }

  .sq-rodape { color: #6B7180; font-size: .8rem; text-align: center; margin-top: 36px; }
  .sq-rodape a { color: #9AA0AE; }
</style>
"""

LOGO = (pathlib.Path(__file__).with_name("logo.svg")).read_text(encoding="utf-8")  # quadro torto, cantos, scanner e brilho da IA

ETAPAS = ["Foto do quadro", "Cantos", "Quadro tratado", "Resumo com IA"]


def estilo():
    st.markdown(CSS, unsafe_allow_html=True)


def cabecalho():
    st.markdown(
        f"""<div class="sq-hero"><div class="sq-logo">{LOGO}</div><div>
        <p class="sq-titulo">Scanner de Quadro</p>
        <div class="sq-sub">Fotografe o quadro da aula e receba ele reto, limpo e resumido.</div></div></div>""",
        unsafe_allow_html=True)


def barra_etapas(atual, lugar=None):
    """atual: 1 a 4 (a etapa em andamento); as anteriores aparecem como feitas.
    `lugar`: um st.empty() no topo, para a barra ser atualizada conforme o aluno avança."""
    itens = []
    for i, nome in enumerate(ETAPAS, 1):
        classe = "feita" if i < atual else "atual" if i == atual else ""
        marca = "✓" if i < atual else str(i)
        itens.append(f'<div class="sq-etapa {classe}"><span class="n">{marca}</span>{html.escape(nome)}</div>')
    (lugar or st).markdown(f'<div class="sq-etapas">{"".join(itens)}</div>', unsafe_allow_html=True)


def secao(numero, titulo, subtitulo=""):
    st.markdown(
        f'<div class="sq-secao"><span class="n">{numero}</span><h3>{html.escape(titulo)}</h3></div>'
        + (f'<p class="sq-secao-sub">{html.escape(subtitulo)}</p>' if subtitulo else ""),
        unsafe_allow_html=True)


def numeros(itens):
    """Grade de números do resultado: lista de (rótulo, valor)."""
    st.markdown('<div class="sq-numeros">' + "".join(
        f'<div class="sq-num"><span>{html.escape(str(a))}</span><b>{html.escape(str(b))}</b></div>' for a, b in itens)
        + "</div>", unsafe_allow_html=True)


def rodape():
    st.markdown('<div class="sq-rodape">Projeto A3 · Estruturas Matemáticas e Computação Gráfica · UNIFACS 2026.2 · '
                '<a href="https://github.com/AgenciaDoisDev/scanner-quadro" target="_blank">código no GitHub</a></div>',
                unsafe_allow_html=True)
