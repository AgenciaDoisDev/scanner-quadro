"""PDF do resumo da aula: tema, quadro tratado, resumo, explicação e transcrição.

Usa as fontes padrão do PDF (Helvetica, Courier), que só têm o alfabeto latino. Os símbolos
que a IA costuma usar (setas, letras gregas, ≠, ♂, ♀...) são trocados por equivalentes
legíveis antes de escrever, em vez de sair "?" ou dar erro.
"""
import io
from datetime import datetime

import numpy as np
from fpdf import FPDF
from PIL import Image

TROCAS = {
    "→": "->", "←": "<-", "↔": "<->", "⇒": "=>", "⇔": "<=>", "↑": "^", "↓": "v",
    "≠": "!=", "≤": "<=", "≥": ">=", "≈": "~", "∝": "~", "−": "-", "–": "-", "—": "-",
    "…": "...", "“": '"', "”": '"', "‘": "'", "’": "'", "•": "-", "∑": "soma", "√": "raiz",
    "∞": "infinito", "∈": "em", "∉": "fora de", "∪": "U", "∩": "inter", "ᵀ": "^T", "⁻¹": "^-1",
    "α": "alfa", "β": "beta", "γ": "gama", "δ": "delta", "θ": "teta", "λ": "lambda",
    "μ": "mi", "π": "pi", "σ": "sigma", "Σ": "Sigma", "Δ": "Delta", "ω": "omega",
    "♂": "(masc.)", "♀": "(fem.)", "₁": "1", "₂": "2", "₃": "3", "₄": "4",
}


def latino(texto):
    """Texto que cabe nas fontes padrão do PDF (latin-1)."""
    texto = str(texto)
    for de, para in TROCAS.items():
        texto = texto.replace(de, para)
    return texto.encode("latin-1", "replace").decode("latin-1")


def pdf_do_resumo(resultado, quadro=None):
    """Monta o PDF e devolve os bytes. `quadro`: imagem do quadro tratado (matriz ou PIL)."""
    from scanner.ia import normalizar
    n = normalizar(resultado)
    pdf = FPDF(format="A4")
    pdf.set_auto_page_break(auto=True, margin=18)
    pdf.set_margins(18, 18, 18)
    pdf.add_page()
    largura = pdf.w - pdf.l_margin - pdf.r_margin

    pdf.set_font("Helvetica", "B", 9)
    pdf.set_text_color(255, 75, 75)
    pdf.cell(0, 6, latino("RESUMO DA AULA · SCANNER DE QUADRO COM IA"), new_x="LMARGIN", new_y="NEXT")
    pdf.set_text_color(20, 20, 20)
    pdf.set_font("Helvetica", "B", 17)
    pdf.multi_cell(0, 8, latino(n["tema"]), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(3)

    if quadro is not None:
        img = quadro if isinstance(quadro, Image.Image) else Image.fromarray(np.asarray(quadro).astype(np.uint8))
        img = img.convert("RGB")
        altura = largura * img.height / img.width
        if altura > 95:  # não deixa o quadro ocupar a página toda
            altura = 95
        buf = io.BytesIO(); img.save(buf, format="JPEG", quality=85); buf.seek(0)
        w_img = altura * img.width / img.height
        pdf.image(buf, x=pdf.l_margin + (largura - w_img) / 2, w=w_img, h=altura)
        pdf.ln(4)

    def secao(titulo):
        pdf.ln(2)
        pdf.set_font("Helvetica", "B", 12)
        pdf.set_text_color(255, 75, 75)
        pdf.cell(0, 7, latino(titulo), new_x="LMARGIN", new_y="NEXT")
        pdf.set_text_color(20, 20, 20)

    secao("Resumo")
    for titulo, detalhe in n["resumo"]:
        pdf.set_font("Helvetica", "B", 11)
        pdf.multi_cell(0, 6, latino(f"- {titulo}"), new_x="LMARGIN", new_y="NEXT")
        if detalhe:
            pdf.set_font("Helvetica", "", 10.5)
            pdf.set_x(pdf.l_margin + 4)
            pdf.multi_cell(0, 5.5, latino(detalhe), new_x="LMARGIN", new_y="NEXT")

    secao("Explicação")
    pdf.set_font("Helvetica", "", 11)
    for paragrafo in [x for x in n["explicacao"].split("\n") if x.strip()]:
        pdf.multi_cell(0, 6, latino(paragrafo), new_x="LMARGIN", new_y="NEXT")
        pdf.ln(1.5)

    if n["conceitos"]:
        secao("Conceitos-chave")
        for termo, definicao in n["conceitos"]:
            pdf.set_font("Helvetica", "B", 10.5)
            pdf.write(5.5, latino(termo + ": "))
            pdf.set_font("Helvetica", "", 10.5)
            pdf.write(5.5, latino(definicao))
            pdf.ln(7)

    if n["transcricao"]:
        secao("Transcrição do quadro")
        pdf.set_font("Courier", "", 9.5)
        pdf.multi_cell(0, 5, latino(n["transcricao"]), new_x="LMARGIN", new_y="NEXT")

    pdf.ln(4)
    pdf.set_font("Helvetica", "I", 8)
    pdf.set_text_color(130, 130, 130)
    pdf.cell(0, 5, latino(f"Gerado em {datetime.now():%d/%m/%Y %H:%M} pelo Scanner de Quadro com IA."))
    return bytes(pdf.output())
