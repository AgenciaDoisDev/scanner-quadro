"""Foto clicável: devolve a posição do clique para marcar os 4 cantos do quadro.

Inspirado no streamlit-image-coordinates (MIT, Zachary Blackwood). Feito à parte porque o
original media a altura da foto antes de o CSS carregar: no site (mais lento) a moldura ficava
com a altura da foto original e sobrava um espaço vazio enorme. Aqui o estilo vai embutido no
HTML e um ResizeObserver acerta a altura sempre que a foto muda de tamanho.
"""
import base64
import io
import os

import streamlit.components.v1 as components

_componente = components.declare_component(
    "clique_foto", path=os.path.join(os.path.dirname(os.path.abspath(__file__)), "frontend"))


def clique_foto(imagem, key, qualidade=85):
    """Mostra a imagem (PIL) na largura da coluna. Devolve {x, y, width, height, unix_time}
    do último clique, em pixels da imagem como ela apareceu na tela, ou None."""
    buf = io.BytesIO()
    imagem.convert("RGB").save(buf, format="JPEG", quality=qualidade)
    src = "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()
    return _componente(src=src, key=key, default=None)
