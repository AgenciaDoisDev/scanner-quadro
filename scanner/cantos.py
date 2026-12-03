"""Sugestão automática dos 4 cantos do quadro (o usuário confere e pode refazer).

Ideia: a moldura do quadro são 4 retas. A transformada de Hough acha as retas da foto;
de cada par de retas quase horizontais e par de quase verticais sai um quadrilátero,
e fica o que tem mais borda de verdade sobre os 4 lados.

  1. Bordas: Sobel (convolução) numa cópia reduzida da foto.
  2. Hough: cada pixel de borda (x, y) vota nas retas  ρ = x·cos θ + y·sen θ  que passam
     por ele; as retas mais votadas são as candidatas.
  3. Cantos: interseção de duas retas = sistema 2×2, resolvido pela mesma eliminação de Gauss
     da homografia.
  4. Nota de cada quadrilátero = (fração dos lados sobre bordas)² · √(área / área da foto)
     · √(fração do interior com a mesma cor de fundo).
"""
import itertools

import numpy as np
from PIL import Image

from . import config
from .geometria import ordenar_cantos, resolver_gauss
from .preprocessamento import dilatar, media_local, sobel, suavizar


def reduzir(f, lado):
    """Cópia da imagem com o maior lado = `lado`. Devolve (imagem, escala)."""
    e = lado / max(f.shape)
    img = Image.fromarray(np.clip(f, 0, 255).astype(np.uint8))
    img = img.resize((max(1, round(f.shape[1] * e)), max(1, round(f.shape[0] * e))), Image.BILINEAR)
    return np.asarray(img, dtype=float), e


def hough(B, n_theta=180):
    """Acumulador de Hough: acc[ρ + diag, θ] = nº de pixels de borda sobre a reta (ρ, θ)."""
    ys, xs = np.nonzero(B)
    thetas = np.deg2rad(np.arange(n_theta) * 180.0 / n_theta)
    diag = int(np.ceil(np.hypot(*B.shape)))
    rho = np.round(np.outer(xs, np.cos(thetas)) + np.outer(ys, np.sin(thetas))).astype(int) + diag
    idx = rho * n_theta + np.arange(n_theta)          # índice achatado (ρ, θ)
    acc = np.bincount(idx.ravel(), minlength=(2 * diag + 1) * n_theta).reshape(2 * diag + 1, n_theta)
    return acc, thetas, diag


def melhores_retas(acc, thetas, diag, n, horizontal):
    """As n retas mais votadas de uma orientação, sem repetir a mesma reta (supressão de vizinhos)."""
    graus = np.rad2deg(thetas)
    lim = config.INCLINACAO_MAX_LADO
    if horizontal:
        ok = np.abs(graus - 90) <= lim
    else:
        ok = (graus <= lim) | (graus >= 180 - lim)
    a = acc * ok[None, :]
    retas = []
    for i in np.argsort(a, axis=None)[::-1]:
        r, t = np.unravel_index(i, a.shape)
        if a[r, t] == 0 or len(retas) == n:
            break
        rho, th = r - diag, thetas[t]
        perto = False
        for rho2, th2 in retas:  # mesma reta? (θ é cíclico: θ ≈ 180° equivale a θ ≈ 0° com ρ trocado)
            dt = abs(np.rad2deg(th - th2))
            if (dt <= 4 and abs(rho - rho2) <= 8) or (dt >= 176 and abs(rho + rho2) <= 8):
                perto = True
                break
        if not perto:
            retas.append((float(rho), float(th)))
    return retas


def intersecao(r1, r2):
    """Ponto (x, y) onde as retas se cruzam: resolve  [cos θᵢ  sen θᵢ] · [x, y]ᵀ = ρᵢ."""
    A = [[np.cos(r1[1]), np.sin(r1[1])], [np.cos(r2[1]), np.sin(r2[1])]]
    try:
        return resolver_gauss(A, [r1[0], r2[0]])
    except ValueError:  # retas paralelas: det A = 0
        return None


BORDA_DA_FOTO = 0.6  # apoio dado a um lado que coincide com a borda da foto


def apoio(a, b, perto):
    """Fração dos pontos do segmento a→b que caem sobre bordas (0 se sair da imagem)."""
    t = np.linspace(0, 1, 60)
    xs = np.round(a[0] + (b[0] - a[0]) * t).astype(int)
    ys = np.round(a[1] + (b[1] - a[1]) * t).astype(int)
    alt, larg = perto.shape
    dentro = (xs >= -2) & (xs < larg + 2) & (ys >= -2) & (ys < alt + 2)
    if dentro.mean() < 0.9:
        return 0.0
    na_borda = (np.minimum(xs, larg - 1 - xs) <= 2) | (np.minimum(ys, alt - 1 - ys) <= 2)
    if na_borda.mean() > 0.8:  # lado sobre a borda da foto: o quadro continua fora dela
        return BORDA_DA_FOTO
    xs, ys = np.clip(xs, 0, larg - 1), np.clip(ys, 0, alt - 1)
    return float(perto[ys, xs].mean())


def area(q):
    """Área do polígono pela fórmula do cadarço (shoelace)."""
    x, y = q[:, 0], q[:, 1]
    return 0.5 * abs(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)))


def uniformidade(fundo, q):
    """Fração do interior do quadrilátero q com a mesma cor de fundo (o quadro é liso; parede,
    chão e móveis, não). `fundo`: média local (em cada canal) de uma cópia bem pequena da foto."""
    alt, larg = fundo.shape[:2]
    yy, xx = np.mgrid[0:alt, 0:larg]
    dentro = np.ones((alt, larg), bool)
    for n in range(4):  # ponto dentro do polígono convexo: mesmo lado de todas as arestas
        (x0, y0), (x1, y1) = q[n], q[(n + 1) % 4]
        dentro &= (x1 - x0) * (yy - y0) - (y1 - y0) * (xx - x0) >= 0
    if dentro.sum() < 20:
        return 0.0
    v = fundo[dentro]
    if v.ndim == 2:   # colorido: distância de cor até a cor mediana do interior
        return float((np.linalg.norm(v - np.median(v, axis=0), axis=-1) < config.TOM_IGUAL * 1.4).mean())
    return float((np.abs(v - np.median(v)) < config.TOM_IGUAL).mean())


def sugerir_cantos(foto):
    """Devolve os 4 cantos sugeridos (em pixels da foto original) ou None se não achar.
    `foto`: colorida (melhor: a cor ajuda a separar quadro e parede) ou em tons de cinza."""
    foto = np.asarray(foto, dtype=float)
    rgb = foto if foto.ndim == 3 else np.repeat(foto[..., None], 3, axis=2)
    cinza = rgb @ np.array([0.299, 0.587, 0.114])
    f, e = reduzir(cinza, config.LADO_CANTOS)
    bordas = (sobel(suavizar(f)) > config.LIMIAR_BORDA).astype(np.uint8)
    if bordas.sum() < 50:
        return None
    perto = dilatar(bordas, 5) > 0
    pequena, e2 = reduzir(f, 120)
    fundo = media_local(pequena, 5)
    # a cor separa melhor o quadro da parede do que só o cinza
    pequena_rgb = np.asarray(Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8)).resize(
        (pequena.shape[1], pequena.shape[0]), Image.BILINEAR), dtype=float)
    fundo = np.stack([media_local(pequena_rgb[..., c], 5) for c in range(3)], -1)
    acc, thetas, diag = hough(bordas)
    hs = melhores_retas(acc, thetas, diag, config.N_RETAS, horizontal=True)
    vs = melhores_retas(acc, thetas, diag, config.N_RETAS, horizontal=False)
    alt, larg = f.shape
    hs += [(0.0, np.pi / 2), (float(alt - 1), np.pi / 2)]   # bordas de cima e de baixo da foto
    vs += [(0.0, 0.0), (float(larg - 1), 0.0)]              # bordas da esquerda e da direita
    area_foto = alt * larg
    canto = {(i, k): intersecao(h, v) for i, h in enumerate(hs) for k, v in enumerate(vs)}

    candidatos = []
    for (i, h1), (j, h2) in itertools.combinations(enumerate(hs), 2):
        for (k, v1), (m, v2) in itertools.combinations(enumerate(vs), 2):
            pts = [canto[i, k], canto[i, m], canto[j, m], canto[j, k]]
            if any(p is None for p in pts):
                continue
            q = ordenar_cantos(pts)
            fr = area(q) / area_foto
            if not (config.AREA_MIN_QUADRO <= fr <= 0.98):
                continue
            ap = np.array([apoio(q[n], q[(n + 1) % 4], perto) for n in range(4)])
            if ap.min() < config.APOIO_MIN_LADO:
                continue
            candidatos.append((ap.mean() ** 2 * np.sqrt(fr), q))

    # nota final = teto · √uniformidade; o teto só diminui, então dá para parar cedo
    melhor, nota_melhor = None, 0.0
    for teto, q in sorted(candidatos, key=lambda c: -c[0]):
        if teto <= nota_melhor:
            break
        nota = teto * np.sqrt(uniformidade(fundo, q * e2))
        if nota > nota_melhor:
            melhor, nota_melhor = q, nota
    return None if melhor is None else melhor / e
