"""Orquestrador — PROCESSAR_FOTO (Entrega 2, pseudocódigo 3.1)."""
import io
import time

import numpy as np
from PIL import Image

from . import config, ia
from .geometria import ordenar_cantos, retangulo_destino, retificar
from .preprocessamento import dilatar, sobel, suavizar, tons_de_cinza
from .realce import (assimetria, binarizar_adaptativo, colorir_escrita, corrigir_iluminacao, realcar,
                     e_quadro_negro, mascara_obstaculo)
from .segmentacao import limpar_manchas, separar_blocos


class CantosInvalidos(ValueError):
    """Os cantos marcados não formam um quadro: o app pede para marcar de novo."""


def processar_foto(rgb, cantos=None, usar_ia=True, apagar_obstaculos=True, cores=True):
    """Executa o pipeline completo. Devolve um dict com cada etapa, avisos e tempos.

    `cantos`: os 4 cantos do quadro marcados pelo usuário (qualquer ordem).
    Sem cantos, usa a foto inteira (sem correção de perspectiva).
    `apagar_obstaculos`: tira do scan a pessoa/objeto na frente (só em quadro branco).
    """
    r = {"avisos": [], "tempos": {}}
    t = time.perf_counter

    t0 = t()
    cinza = tons_de_cinza(rgb)
    suave = suavizar(cinza)
    mag = sobel(suave)
    bordas = (mag > config.LIMIAR_BORDA).astype(np.uint8)
    r.update(original=rgb, cinza=cinza, bordas=bordas)
    r["tempos"]["pré-processamento"] = t() - t0

    t0 = t()
    if cantos is None:
        alt, larg = cinza.shape
        cantos = np.array([[0, 0], [larg - 1, 0], [larg - 1, alt - 1], [0, alt - 1]], float)
    cantos = ordenar_cantos(cantos)
    W, Hd, _ = retangulo_destino(cantos)
    if min(W, Hd) < config.LADO_MIN_QUADRO:
        raise CantosInvalidos(f"O quadro marcado ficou pequeno demais ({W}×{Hd} px). "
                              "Marque os 4 cantos de novo, nas pontas do quadro.")
    try:
        quadro_cor, H = retificar(rgb, cantos)
    except ValueError:  # det A = 0 na eliminação de Gauss: 3 ou 4 cantos na mesma reta
        raise CantosInvalidos("Três ou mais cantos ficaram na mesma reta, então a homografia "
                              "não tem solução (det A = 0). Marque os 4 cantos de novo.")
    quadro = tons_de_cinza(quadro_cor)
    r.update(cantos=cantos, H=H, quadro_cor=quadro_cor.astype(np.uint8))
    r["tempos"]["homografia"] = t() - t0

    t0 = t()
    r["gamma"] = assimetria(quadro)
    r["quadro_negro"] = e_quadro_negro(quadro)
    claro = corrigir_iluminacao(quadro)
    B = binarizar_adaptativo(claro)
    r.update(claro=claro.astype(np.uint8), binaria=B)
    r["tempos"]["iluminação e binarização"] = t() - t0

    t0 = t()
    r["n_tinta"] = int(B.sum())  # n do Teorema 3: pixels de escrita que o flood fill rotula
    limpa, n_comp, n_manchas, forte = limpar_manchas(B)
    r["obstaculo"] = None
    if apagar_obstaculos and not r["quadro_negro"]:
        # No quadro negro o reflexo da luz parece uma "pessoa" e apagaria escrita.
        obst = mascara_obstaculo(quadro)
        if 0 < obst.mean() <= config.AREA_MAX_OBSTACULO:
            zona = dilatar(obst.astype(np.uint8), config.MARGEM_OBSTACULO) > 0
            apagada = int(limpa[zona].sum())
            if apagada >= 0.07 * max(1, int(limpa.sum())):  # só avisa se tirou algo de verdade
                r["obstaculo"] = zona
            limpa[zona] = 0
            forte[zona] = 0
    blocos = separar_blocos(limpa, claro.astype(np.uint8), forte)
    r.update(limpa=limpa, componentes=n_comp, manchas_removidas=n_manchas, blocos=blocos)
    r["scan"] = (255 * (1 - limpa)).astype(np.uint8)  # escrita preta em fundo branco
    # mesma escrita, com a cor da caneta de cada letra (fundo branco)
    r["scan_cor"] = colorir_escrita(quadro_cor, limpa, r["quadro_negro"]) if cores else None
    # versão realçada: fiel à foto (tons e cores), só com a luz corrigida e o contraste esticado
    r["realcado"] = realcar(quadro_cor, r["quadro_negro"])
    if r["obstaculo"] is not None:
        r["realcado"][r["obstaculo"]] = 255   # a pessoa apagada também some daqui
    r["tempos"]["flood fill e blocos"] = t() - t0
    if not blocos:
        r["avisos"].append("Nenhum bloco de escrita encontrado.")

    r["ia"] = None
    if usar_ia and blocos:
        if not ia.disponivel():
            r["avisos"].append("Resumo indisponível: configure ANTHROPIC_API_KEY no arquivo .env.")
        else:
            t0 = t()
            try:
                r["ia"] = ia.resumir_com_ia(r["claro"], blocos)
            except Exception as e:  # rede, chave inválida, resposta fora do formato
                r["avisos"].append(f"Resumo indisponível: {e}")
            r["tempos"]["IA"] = t() - t0
    return r


def gerar_pdf(imagem):
    """Exporta a imagem tratada em PDF (Pillow)."""
    buf = io.BytesIO()
    Image.fromarray(imagem).convert("RGB").save(buf, format="PDF", resolution=150)
    return buf.getvalue()
