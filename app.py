"""Interface do BoardScan (Scanner de Quadro com IA).  Rodar com:  streamlit run app.py"""
import html
import io
import os

import hashlib
import importlib
import sys

import numpy as np
import streamlit as st
from PIL import Image, ImageDraw

# Ao receber uma atualização, o Streamlit Cloud reroda este arquivo mas pode manter na memória
# versões antigas dos módulos do sistema (já deu AttributeError e ValueError por isso). Se algum
# arquivo mudou, recarrega todos, na ordem das dependências.
_MODULOS = ["scanner.config", "scanner.preprocessamento", "scanner.geometria", "scanner.segmentacao",
            "scanner.realce", "scanner.cantos", "scanner.captura", "scanner.ia", "scanner.pipeline",
            "componentes.visual", "componentes.clique_foto", "componentes.copiar", "componentes.resumo_pdf"]


def _recarregar_se_mudou():
    raiz = os.path.dirname(os.path.abspath(__file__))
    assinatura = hashlib.md5()
    for nome in _MODULOS:
        caminho = os.path.join(raiz, *nome.split("."))
        caminho = caminho + ".py" if os.path.exists(caminho + ".py") else os.path.join(caminho, "__init__.py")
        with open(caminho, "rb") as arq:
            assinatura.update(arq.read())
    assinatura = assinatura.hexdigest()
    if sys.modules.get("_scanner_assinatura") != assinatura:
        for nome in _MODULOS:
            if nome in sys.modules:
                importlib.reload(sys.modules[nome])
        sys.modules["_scanner_assinatura"] = assinatura


_recarregar_se_mudou()

from componentes.clique_foto import clique_foto, foto_para_tela
from componentes.copiar import botao_copiar
from componentes.resumo_pdf import pdf_do_resumo
from componentes.visual import barra_etapas, cabecalho, estilo, numeros, secao

from scanner.captura import carregar
from scanner.cantos import sugerir_cantos
from scanner import ia
from scanner.pipeline import CantosInvalidos, gerar_pdf, processar_foto

# cantos do quadro na amostra sintética (gerada por gerar_amostra.py)
CANTOS_AMOSTRA = [(232, 173), (1416, 256), (1346, 1061), (177, 959)]
ALTURA_MAX = 420  # px: imagens de resultado não passam disso (tela grande e projetor)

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

st.set_page_config(page_title="BoardScan · Scanner de quadro com IA", page_icon=os.path.join(os.path.dirname(os.path.abspath(__file__)), "componentes", "logo.png"), layout="wide")
estilo()
cabecalho()
barra = st.empty()          # barra de etapas, atualizada conforme o aluno avança
barra_etapas(1, barra)


@st.cache_data(show_spinner=False)
def sugerir(dados):
    """Cantos sugeridos pela transformada de Hough (scanner/cantos.py), ou None."""
    return sugerir_cantos(carregar(dados))   # colorida: a cor ajuda a separar quadro e parede


VERSAO_PIPELINE = 3  # aumente quando o resultado de processar_foto mudar: o cache antigo deixa de valer


@st.cache_data(show_spinner=False)
def rodar(dados, cantos, apagar=True, cores=True, versao=VERSAO_PIPELINE):
    return processar_foto(carregar(dados), cantos=np.array(cantos), usar_ia=False,
                          apagar_obstaculos=apagar, cores=cores)


@st.cache_data(show_spinner=False)
def resumir(dados, cantos, apagar=True):
    """Chama a IA (pago). Fica em cache: a mesma foto com os mesmos cantos não paga de novo."""
    r = rodar(dados, cantos, apagar, True, VERSAO_PIPELINE)
    return ia.resumir_com_ia(r["claro"], r["blocos"])


def largura(img, altura_max=ALTURA_MAX):
    """Largura em px para a imagem ficar com no máximo `altura_max` de altura."""
    h, w = (img.height, img.width) if hasattr(img, "height") else np.asarray(img).shape[:2]
    return max(160, int(altura_max * w / h))


def png(img):
    buf = io.BytesIO()
    Image.fromarray(np.asarray(img)).save(buf, format="PNG")
    return buf.getvalue()


def plural(n, um, varios):
    return f"{n} {um if n == 1 else varios}"


def texto_do_resumo(res):
    """Resumo da IA em texto simples, para copiar."""
    n = ia.normalizar(res)
    partes = [n["tema"], "", "RESUMO"]
    partes += [f"- {t}" + (f": {d}" if d else "") for t, d in n["resumo"]]
    partes += ["", "EXPLICAÇÃO", n["explicacao"]]
    if n["conceitos"]:
        partes += ["", "CONCEITOS-CHAVE"] + [f"- {t}: {d}" for t, d in n["conceitos"]]
    partes += ["", "TRANSCRIÇÃO DO QUADRO", n["transcricao"]]
    return "\n".join(partes) + "\n"


# ============================================================= 1. foto do quadro
# A escolha da foto fica no topo da página (não na barra lateral): no celular a barra
# lateral vem escondida e a pessoa não acharia onde enviar a foto.
with st.container(border=True):
    secao(1, "Foto do quadro", "Tire a foto na hora ou envie uma da galeria. Pode ser torta, com reflexo ou sombra.")
    modo = st.segmented_control("Origem", ["Enviar ou tirar foto", "Câmera do navegador", "Amostra de teste"],
                                default="Enviar ou tirar foto", label_visibility="collapsed")
    arquivo = None
    if modo == "Câmera do navegador":
        st.caption("A câmera do navegador tira foto em resolução baixa. Para letra pequena, "
                   "prefira “Enviar ou tirar foto”.")
        arquivo = st.camera_input("Tire a foto do quadro")
    elif modo == "Amostra de teste":
        caminho = os.path.join("amostras", "quadro_sintetico.jpg")
        if os.path.exists(caminho):
            arquivo = open(caminho, "rb")
        else:
            st.warning("Rode `python gerar_amostra.py` para criar a amostra.", icon=":material/warning:")
    else:
        arquivo = st.file_uploader("No celular, toque em “Browse files” e escolha a câmera ou a galeria.",
                                   type=["jpg", "jpeg", "png"])
    cores = True
    apagar = st.toggle("Apagar pessoa na frente do quadro", value=True,
                       help="Só em quadro branco. A escrita que a pessoa tapava não aparece na foto, "
                            "então some junto.")

if arquivo is None:
    st.stop()

dados = arquivo.read()
try:
    rgb = carregar(dados)
except Exception:
    st.error("Não consegui abrir essa imagem. Envie uma foto em JPG ou PNG.", icon=":material/broken_image:")
    st.stop()
alt, larg = rgb.shape[:2]
barra_etapas(2, barra)

# ============================================================= 2. cantos
# Os pontos ficam na sessão; trocar de foto zera. "versao" muda quando o Python troca os pontos
# (foto nova, desfazer, limpar), e só aí a tela substitui os pontos que tem.
LARG_TELA = 1000
escala = LARG_TELA / larg
chave_foto = hash(dados)
# valores padrão: uma sessão aberta numa versão anterior do app pode não ter algum deles
for nome_estado, padrao in (("versao", 0), ("pontos", []), ("sugerido", False)):
    st.session_state.setdefault(nome_estado, padrao)
if st.session_state.get("foto") != chave_foto:
    st.session_state.foto = chave_foto
    st.session_state.versao = st.session_state.get("versao", 0) + 1
    if modo == "Amostra de teste":
        st.session_state.pontos, st.session_state.sugerido = list(CANTOS_AMOSTRA), False
    else:  # o sistema sugere os cantos; o aluno confere e, se precisar, arrasta
        sugestao = sugerir(dados)   # sem spinner: um elemento a mais aqui mudaria a posição da foto e a recriaria
        st.session_state.pontos = [] if sugestao is None else [tuple(map(float, p)) for p in sugestao]
        st.session_state.sugerido = sugestao is not None


def trocar_pontos(novos):
    st.session_state.pontos = novos
    st.session_state.versao += 1


@st.cache_data(show_spinner=False, max_entries=4)
def previa_jpeg(dados):
    img = Image.fromarray(carregar(dados))
    return foto_para_tela(img.resize((LARG_TELA, round(img.height * LARG_TELA / img.width))))


with st.container(border=True):
    secao(2, "Cantos do quadro", "Toque nos 4 cantos, em qualquer ordem, e arraste os pontos para ajustar.")

    # Numa tela grande a foto não pode ocupar a largura toda, senão fica mais alta que a tela e
    # não dá para ver os 4 cantos sem rolar (projetor). A largura vira uma fração que deixa a altura
    # da foto em ~40% da largura da página. No celular as colunas se empilham e a foto ocupa a tela.
    fracao = min(1.0, 0.40 * larg / alt)
    if fracao < 0.98:
        margem = (1 - fracao) / 2
        area_foto = st.columns([margem, fracao, margem])[1]
    else:
        area_foto = st.container()
    # o que a tela mandou (marcou ou arrastou) entra antes de desenhar; resposta de versão antiga é ignorada
    chave = f"cantos_{chave_foto}"
    resposta = st.session_state.get(chave)
    if resposta and resposta.get("versao") == st.session_state.versao:
        st.session_state.pontos = [(x / escala, y / escala) for x, y in resposta["pontos"]]
    pontos = st.session_state.pontos
    with area_foto:
        clique_foto(previa_jpeg(dados), [(x * escala, y * escala) for x, y in pontos], st.session_state.versao, key=chave)

    c1, c2, c3 = st.columns(3)
    if c1.button("Desfazer último ponto", icon=":material/undo:", width="stretch", disabled=not pontos):
        trocar_pontos(pontos[:-1])
        st.rerun()
    if c2.button("Limpar pontos", icon=":material/delete:", width="stretch", disabled=not pontos):
        trocar_pontos([])
        st.rerun()
    if c3.button("Usar a foto inteira", icon=":material/fit_screen:", width="stretch"):
        trocar_pontos([(0, 0), (larg - 1, 0), (larg - 1, alt - 1), (0, alt - 1)])
        st.rerun()
    # mensagens ficam DEPOIS da foto: um elemento que aparece ou some antes dela a recriaria
    if len(pontos) < 4:
        falta = 4 - len(pontos)
        st.info("Falta 1 canto." if falta == 1 else f"Faltam {falta} cantos.", icon=":material/touch_app:")
    elif st.session_state.get("sugerido"):
        st.success("O sistema encontrou o quadro e sugeriu os cantos. Arraste um ponto se precisar ajustar.",
                   icon=":material/auto_awesome:")

if len(pontos) < 4:
    st.stop()

try:
    with st.spinner("Endireitando e limpando o quadro…"):
        r = rodar(dados, tuple(pontos), apagar, cores, VERSAO_PIPELINE)
except CantosInvalidos as e:
    st.error(str(e), icon=":material/error:")
    st.stop()
scan = r["scan_cor"] if r.get("scan_cor") is not None else r["scan"]  # colorido ou preto e branco
barra_etapas(3, barra)

# ============================================================= 3. quadro tratado
with st.container(border=True):
    secao(3, "Quadro tratado", "Reto, sem sombra e sem manchas. Pronto para estudar ou imprimir.")
    for aviso in r["avisos"]:
        if "IA" not in aviso and "Resumo" not in aviso:
            st.warning(aviso, icon=":material/warning:")
    numeros([("Tipo de quadro", "Negro / verde" if r["quadro_negro"] else "Branco"),
             ("Manchas removidas", f"{r['manchas_removidas']:,}".replace(",", ".")),
             ("Blocos de conteúdo", len(r["blocos"])),
             ("Tempo", f"{sum(r['tempos'].values()):.1f} s".replace(".", ","))])

    estilo_res = st.segmented_control(
        "Estilo", ["Realçado", "Limpo"], default="Realçado", label_visibility="collapsed",
        help="Realçado: fiel à foto, com fundo branco e tinta escura, mantendo tons e cores. "
             "Limpo: só a escrita, binarizada pelo flood fill, com a cor de cada caneta.")
    limpo = estilo_res == "Limpo"
    final = scan if limpo else r.get("realcado", scan)

    c1, c2 = st.columns([1, 1.6])
    original = Image.fromarray(r["original"])
    d = ImageDraw.Draw(original)
    cantos = [tuple(map(float, p)) for p in r["cantos"]]
    d.line(cantos + [cantos[0]], fill=(255, 75, 75), width=6)
    c1.markdown("**Antes**")
    c1.image(original, caption="Foto original, com os cantos marcados", width=largura(original))
    c2.markdown("**Depois**")
    legenda = ("Luz corrigida em cada canal de cor; tons e cores da foto mantidos" if not limpo else
               plural(r["manchas_removidas"], "mancha removida", "manchas removidas")
               + " · " + plural(len(r["blocos"]), "bloco de conteúdo", "blocos de conteúdo"))
    if r.get("obstaculo") is not None:
        legenda += " · pessoa apagada"
    c2.image(final, caption=legenda, width=largura(final, 600))

    b1, b2 = st.columns(2)
    b1.download_button("Baixar PDF do quadro", data=gerar_pdf(final), file_name="quadro.pdf",
                       mime="application/pdf", icon=":material/picture_as_pdf:", width="stretch", type="primary")
    b2.download_button("Baixar imagem (PNG)", data=png(final), file_name="quadro.png",
                       mime="image/png", icon=":material/image:", width="stretch")

# ============================================================= 4. resumo da IA (só quando pedido)
with st.container(border=True):
    secao(4, "Resumo da aula com IA", "A IA lê o quadro já tratado e devolve tema, tópicos e explicação.")
    pedido = (chave_foto, tuple(pontos))
    if not ia.disponivel():
        st.info("Resumo com IA desligado: configure ANTHROPIC_API_KEY no arquivo .env.", icon=":material/key_off:")
    elif not r["blocos"]:
        st.info("Não há escrita para resumir.", icon=":material/info:")
    elif st.session_state.get("pedido_ia") != pedido:
        if st.button("Gerar resumo da aula", icon=":material/auto_awesome:", type="primary"):
            st.session_state.pedido_ia = pedido
            st.rerun()
    else:
        try:
            with st.spinner("A IA está lendo o quadro…"):
                resultado = resumir(dados, tuple(pontos), apagar)
        except Exception as e:  # rede, chave inválida, resposta cortada ou fora do formato
            st.error(f"Resumo indisponível: {e}", icon=":material/error:")
        else:
            barra_etapas(5, barra)
            n = ia.normalizar(resultado)
            st.markdown('<span class="sq-ia-tag">GERADO PELA IA</span>'
                        f'<div class="sq-tema">{html.escape(n["tema"])}</div>', unsafe_allow_html=True)

            st.markdown("**:material/format_list_bulleted: Resumo**")
            st.markdown("\n".join(f"- **{t}**" + (f" — {d}" if d else "") for t, d in n["resumo"]))

            st.markdown("**:material/lightbulb: Explicação**")
            for paragrafo in [x for x in n["explicacao"].split("\n") if x.strip()]:
                st.write(paragrafo)

            if n["conceitos"]:
                st.markdown("**:material/menu_book: Conceitos-chave**")
                st.markdown('<div class="sq-conceitos">' + "".join(
                    f'<div class="sq-conceito"><b>{html.escape(t)}</b><span>{html.escape(d)}</span></div>'
                    for t, d in n["conceitos"]) + "</div>", unsafe_allow_html=True)

            # baixar em PDF ou copiar o resumo
            e1, e2 = st.columns(2)
            e1.download_button("Baixar resumo (PDF)", data=pdf_do_resumo(resultado, final),
                               file_name="resumo-da-aula.pdf", mime="application/pdf",
                               icon=":material/picture_as_pdf:", width="stretch")
            with e2:
                botao_copiar(texto_do_resumo(resultado))
