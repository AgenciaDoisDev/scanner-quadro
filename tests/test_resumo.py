"""PDF e texto do resumo da IA (sem chamar a IA)."""
import numpy as np

from componentes.resumo_pdf import latino, pdf_do_resumo

RESUMO = {"tema": "Genética: genótipo ≠ fenótipo", "resumo": ["Dominante → AA ou Aa", "Assimetria γ < 0"],
          "explicacao": "Cromossomos ♂ ≠ ♀; o resto é igual… “aspas”.", "transcricao": "x′ = H · [x, y, 1]ᵀ"}


def test_pdf_do_resumo_com_simbolos():
    quadro = np.full((300, 750), 255, np.uint8)
    pdf = pdf_do_resumo(RESUMO, quadro)
    assert pdf[:5] == b"%PDF-" and len(pdf) > 2000


def test_simbolos_viram_texto_legivel():
    assert latino("A → B, γ ≠ 0, ♂") == "A -> B, gama != 0, (masc.)"
    assert latino("ação, genética") == "ação, genética"   # acentos ficam
