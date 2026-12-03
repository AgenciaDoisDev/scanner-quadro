"""Interface do Scanner de Quadro com IA.  Rodar com:  streamlit run app.py"""
import os

import numpy as np
import streamlit as st
from PIL import Image, ImageDraw

from componentes.clique_foto import clique_foto
from componentes.copiar import botao_copiar
from componentes.resumo_pdf import pdf_do_resumo

from scanner.captura import carregar
from scanner.cantos import sugerir_cantos
from scanner.geometria import ordenar_cantos
from scanner.preprocessamento import tons_de_cinza
from scanner import ia
from scanner.pipeline import CantosInvalidos, gerar_pdf, processar_foto

# cantos do quadro na amostra sintética (gerada por gerar_amostra.py)
CANTOS_AMOSTRA = [(232, 173), (1416, 256), (1346, 1061), (177, 959)]

# carrega a chave da IA do arquivo .env (no computador) ou dos Secrets (no Streamlit Cloud)
if os.path.exists(".env"):
    for linha in open(".env", encoding="utf-8"):
        if "=" in linha and not linha.strip().startswith("#"):
            k, v = linha.strip().split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"'))
try:
    for k in ("ANTHROPIC_API_KEY", "MODELO_IA"):
        if k in st.secrets:
            os.environ.setdefault(k, str(st.secrets[k]))
except Exception:  # sem arquivo de secrets: tudo bem
    pass

st.set_page_config(page_title="Scanner de Quadro com IA", page_icon=":material/document_scanner:", layout="wide")
st.title(":material/document_scanner: Scanner de Quadro com IA")
# imagens nunca passam da largura da coluna (no celular a largura em px fica maior que a tela)
st.markdown("<style>[data-testid='stImageContainer'] {max-width: 100% !important;} [data-testid='stImageContainer'] img {height: auto !important;}</style>",
            unsafe_allow_html=True)
st.caption("Projeto A3 — Estruturas Matemáticas e Computação Gráfica · UNIFACS 2026.2")

# A escolha da foto fica no topo da página (não na barra lateral): no celular a barra
# lateral vem escondida e a pessoa não acharia onde enviar a foto.
st.subheader(":material/photo_camera: Foto do quadro")
modo = st.radio("Origem", ["Enviar ou tirar foto", "Câmera do navegador", "Amostra de teste"],
                horizontal=True, label_visibility="collapsed")
arquivo = None
if modo == "Enviar ou tirar foto":
    arquivo = st.file_uploader("No celular, toque em “Browse files” e escolha a câmera ou a galeria.",
                               type=["jpg", "jpeg", "png"])
elif modo == "Câmera do navegador":
    st.caption("A câmera do navegador tira foto em resolução baixa. Para letra pequena, "
               "prefira “Enviar ou tirar foto”.")
    arquivo = st.camera_input("Tire a foto do quadro")
else:
    caminho = os.path.join("amostras", "quadro_sintetico.jpg")
    if os.path.exists(caminho):
        arquivo = open(caminho, "rb")
    else:
        st.warning("Rode `python gerar_amostra.py` para criar a amostra.", icon=":material/warning:")
cores = st.toggle("Manter as cores das canetas", value=True,
                  help="Cada letra recebe a cor da caneta que a escreveu (preto, azul, vermelho, verde ou "
                       "amarelo). Desligado, o scan sai em preto e branco.")
apagar = st.toggle("Apagar pessoa ou objeto na frente do quadro", value=True,
                   help="Só em quadro branco. A escrita que a pessoa tapava não aparece na foto, "
                        "então some junto.")


if arquivo is None:
    st.info("Envie ou tire a foto de um quadro (ou escolha a amostra de teste).", icon=":material/add_a_photo:")
    st.stop()

@st.cache_data(show_spinner=False)
def sugerir(dados):
    """Cantos sugeridos pela transformada de Hough (scanner/cantos.py), ou None."""
    return sugerir_cantos(tons_de_cinza(carregar(dados)))


dados = arquivo.read()
try:
    rgb = carregar(dados)
except Exception:
    st.error("Não consegui abrir essa imagem. Envie uma foto em JPG ou PNG.", icon=":material/broken_image:")
    st.stop()
alt, larg = rgb.shape[:2]

# ------------------------------------------------------------- etapa 4: cantos marcados pelo usuário
# Os cliques ficam guardados na sessão; trocar de foto zera a lista.
chave_foto = hash(dados)
if st.session_state.get("foto") != chave_foto:
    st.session_state.foto = chave_foto
    st.session_state.ultimo_clique = None
    if modo == "Amostra de teste":
        st.session_state.pontos, st.session_state.sugerido = list(CANTOS_AMOSTRA), False
    else:  # o sistema sugere os cantos; o aluno confere e, se precisar, refaz
        sugestao = sugerir(dados)
        st.session_state.pontos = [] if sugestao is None else [tuple(map(float, p)) for p in sugestao]
        st.session_state.sugerido = sugestao is not None
pontos = st.session_state.pontos

st.divider()
st.subheader(":material/crop_free: 1. Marque os 4 cantos do quadro")
st.caption("Clique nos 4 cantos, em qualquer ordem. Eles definem a homografia que endireita o quadro.")
if st.session_state.get("sugerido"):
    st.info("O sistema encontrou o quadro e sugeriu os cantos (em vermelho). Se estiverem errados, "
            "use “Limpar pontos” e clique nos 4 cantos.", icon=":material/auto_awesome:")
LARG_TELA = 1000
escala = LARG_TELA / larg
previa = Image.fromarray(rgb).resize((LARG_TELA, round(alt * escala)))
d = ImageDraw.Draw(previa)
pts = [(x * escala, y * escala) for x, y in pontos]
if len(pts) == 4:
    pts = [tuple(p) for p in ordenar_cantos(pts)]
    d.line(pts + [pts[0]], fill=(255, 40, 40), width=3)
for x, y in pts:
    d.ellipse((x - 7, y - 7, x + 7, y + 7), outline=(255, 40, 40), width=3)

# A chave muda com a foto: assim o componente começa vazio e não traz o último clique
# da foto anterior.
# A foto ocupa a largura da coluna (cabe no celular); o clique volta para a escala
# da foto original por clique["width"], a largura em que ela apareceu.
# Numa tela grande a foto não pode ocupar a largura toda, senão fica mais alta que a tela e
# não dá para ver os 4 cantos sem rolar (projetor, monitor grande). A largura vira uma fração que deixa a altura
# da foto em ~40% da largura da página (foto em pé fica mais estreita). No celular as colunas
# do Streamlit se empilham e a foto volta a ocupar a tela toda.
fracao = min(1.0, 0.40 * larg / alt)
if fracao < 0.98:
    margem = (1 - fracao) / 2
    area_foto = st.columns([margem, fracao, margem])[1]
else:
    area_foto = st.container()
with area_foto:
    clique = clique_foto(previa, key=f"cantos_{chave_foto}")
if clique and clique != st.session_state.ultimo_clique:
    st.session_state.ultimo_clique = clique
    if len(pontos) < 4:
        f = larg / clique["width"]  # da imagem na tela para a foto original
        pontos.append((clique["x"] * f, clique["y"] * f))
        st.rerun()

c1, c2, c3 = st.columns(3)
if c1.button("Desfazer último ponto", icon=":material/undo:", width="stretch", disabled=not pontos):
    pontos.pop()
    st.rerun()
if c2.button("Limpar pontos", icon=":material/delete:", width="stretch", disabled=not pontos):
    pontos.clear()
    st.rerun()
if c3.button("Usar a foto inteira", icon=":material/fit_screen:", width="stretch"):
    pontos[:] = [(0, 0), (larg - 1, 0), (larg - 1, alt - 1), (0, alt - 1)]
    st.rerun()

if len(pontos) < 4:
    falta = 4 - len(pontos)
    st.info("Falta 1 canto." if falta == 1 else f"Faltam {falta} cantos.", icon=":material/touch_app:")
    st.stop()


@st.cache_data(show_spinner=False)
def rodar(dados, cantos, apagar=True, cores=True):
    return processar_foto(carregar(dados), cantos=np.array(cantos), usar_ia=False,
                          apagar_obstaculos=apagar, cores=cores)


@st.cache_data(show_spinner=False)
def resumir(dados, cantos, apagar=True):
    """Chama a IA (pago). Fica em cache: a mesma foto com os mesmos cantos não paga de novo."""
    r = rodar(dados, cantos, apagar)
    return ia.resumir_com_ia(r["claro"], r["blocos"])


try:
    with st.spinner("Processando…"):
        r = rodar(dados, tuple(pontos), apagar, cores)
except CantosInvalidos as e:
    st.error(str(e), icon=":material/error:")
    st.stop()
scan = r["scan_cor"] if r.get("scan_cor") is not None else r["scan"]  # colorido ou preto e branco

ALTURA_MAX = 420  # px: imagens de resultado não passam disso (tela grande e projetor)


def largura(img):
    """Largura em px para a imagem ficar com no máximo ALTURA_MAX de altura."""
    h, w = (img.height, img.width) if hasattr(img, "height") else np.asarray(img).shape[:2]
    return max(160, int(ALTURA_MAX * w / h))


st.divider()
st.subheader(":material/auto_fix_high: 2. Resultado")
for aviso in r["avisos"]:
    st.warning(aviso, icon=":material/warning:")

# ------------------------------------------------------------- antes e depois
c1, c2 = st.columns(2)
original = Image.fromarray(r["original"])
d = ImageDraw.Draw(original)
cantos = [tuple(map(float, p)) for p in r["cantos"]]
d.line(cantos + [cantos[0]], fill=(255, 40, 40), width=6)
c1.subheader("Foto original")
c1.image(original, caption="Em vermelho: cantos marcados", width=largura(original))
c2.subheader("Quadro tratado")
def plural(n, um, varios):
    return f"{n} {um if n == 1 else varios}"


c2.image(scan, caption=plural(r["manchas_removidas"], "mancha removida", "manchas removidas")
         + " · " + plural(len(r["blocos"]), "bloco de conteúdo", "blocos de conteúdo")
         + (" · pessoa/objeto apagado" if r.get("obstaculo") is not None else ""), width=largura(scan))

b1, b2 = st.columns(2)
b1.download_button("Baixar PDF (escaneado)", data=gerar_pdf(scan), file_name="quadro.pdf",
                   mime="application/pdf", icon=":material/picture_as_pdf:", width="stretch")
b2.download_button("Baixar PDF (tons de cinza)", data=gerar_pdf(r["claro"]), file_name="quadro_cinza.pdf",
                   mime="application/pdf", icon=":material/picture_as_pdf:", width="stretch")

# ------------------------------------------------------------- resumo da IA (só quando pedido)
def texto_do_resumo(res):
    """Resumo da IA em texto simples, para copiar."""
    itens = res.get("resumo", [])
    itens = [itens] if isinstance(itens, str) else list(itens)
    return (f"{res.get('tema', 'Resumo da aula')}\n\nRESUMO\n" + "\n".join(f"- {i}" for i in itens)
            + f"\n\nEXPLICAÇÃO\n{res.get('explicacao', '')}"
            + f"\n\nTRANSCRIÇÃO DO QUADRO\n{res.get('transcricao', '')}\n")


st.divider()
pedido = (chave_foto, tuple(pontos))
if not ia.disponivel():
    st.info("Resumo com IA desligado: configure ANTHROPIC_API_KEY no arquivo .env.", icon=":material/key_off:")
elif not r["blocos"]:
    st.info("Não há escrita para resumir.", icon=":material/info:")
elif st.session_state.get("pedido_ia") != pedido:
    if st.button("Gerar resumo da aula com IA", icon=":material/auto_awesome:", type="primary"):
        st.session_state.pedido_ia = pedido
        st.rerun()
else:
    try:
        with st.spinner("A IA está lendo o quadro…"):
            resultado = resumir(dados, tuple(pontos), apagar)
    except Exception as e:  # rede, chave inválida, resposta cortada ou fora do formato
        st.error(f"Resumo indisponível: {e}", icon=":material/error:")
    else:
        st.header(f":material/school: {resultado.get('tema', 'Resumo da aula')}")
        st.subheader(":material/format_list_bulleted: Resumo")
        itens = resultado.get("resumo", [])
        for item in [itens] if isinstance(itens, str) else itens:
            st.markdown(f"- {item}")
        st.subheader(":material/lightbulb: Explicação")
        st.write(resultado.get("explicacao", ""))
        with st.expander("Transcrição do quadro", icon=":material/notes:"):
            st.text(resultado.get("transcricao", ""))

        # baixar em PDF ou copiar o resumo
        e1, e2 = st.columns(2)
        e1.download_button("Baixar resumo (PDF)", data=pdf_do_resumo(resultado, scan),
                           file_name="resumo-da-aula.pdf", mime="application/pdf",
                           icon=":material/picture_as_pdf:", width="stretch")
        with e2:
            botao_copiar(texto_do_resumo(resultado))
