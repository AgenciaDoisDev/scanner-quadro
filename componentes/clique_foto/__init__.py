"""Foto com os 4 cantos do quadro: tocar para marcar, arrastar para ajustar.

Inspirado no streamlit-image-coordinates (MIT, Zachary Blackwood), mas feito à parte:
- a foto vai para a tela uma vez só e os pontos são desenhados por cima (SVG), então marcar,
  arrastar ou desfazer não recarrega a imagem;
- os cantos podem ser arrastados com o mouse ou com o dedo;
- a altura da moldura acompanha a foto (ResizeObserver), sem espaço sobrando.
"""
import base64
import io
import os

import streamlit as st
import streamlit.components.v1 as components

_componente = components.declare_component(
    "clique_foto", path=os.path.join(os.path.dirname(os.path.abspath(__file__)), "frontend"))


@st.cache_data(show_spinner=False, max_entries=8)
def _src(dados_jpeg):
    return "data:image/jpeg;base64," + base64.b64encode(dados_jpeg).decode()


def foto_para_tela(imagem, qualidade=85):
    """Bytes JPEG da imagem (PIL), para mandar à tela uma vez só."""
    buf = io.BytesIO()
    imagem.convert("RGB").save(buf, format="JPEG", quality=qualidade)
    return buf.getvalue()


def clique_foto(jpeg, pontos, versao, key):
    """Mostra a foto (bytes JPEG) com os `pontos` (pixels dessa imagem).

    Devolve {pontos, versao} quando o usuário marca ou arrasta um canto, ou None.
    `versao` muda quando o Python troca os pontos (desfazer, limpar, foto nova); só então a
    tela substitui os pontos que tem. Resposta com versão antiga é ignorada pelo app.
    """
    return _componente(src=_src(jpeg), pontos=[[float(x), float(y)] for x, y in pontos],
                       versao=versao, key=key, default=None)
