"""Etapa 6 — correção de iluminação e binarização adaptativa (Entrega 1, seções 5.5 e 5.6)."""
import numpy as np

from . import config
from .preprocessamento import media_local


def assimetria(f):
    """γ = E[(f − μ)³] / σ³, o 3º momento padronizado dos tons (0 se a imagem for lisa)."""
    f = np.asarray(f, dtype=float).ravel()
    sigma = f.std()
    if sigma < 1e-9:
        return 0.0
    return float(((f - f.mean()) ** 3).mean() / sigma ** 3)


def e_quadro_negro(f):
    """Quadro negro/verde: a escrita (giz) é mais CLARA que o fundo.

    1. Tom do fundo = mediana dos tons (a escrita é minoria, então a mediana é o fundo).
       Abaixo de FUNDO_NEGRO é quadro negro; acima de FUNDO_BRANCO, quadro branco.
    2. Na faixa do meio (quadro verde bem iluminado, quadro branco na sombra) decide a
       assimetria  γ = E[(f − μ)³] / σ³: a escrita forma uma "cauda" no histograma,
       escura no quadro branco (γ < 0) e clara no quadro negro (γ > 0).
    A média não serve: um quadro verde iluminado pode ter média acima de 100.
    """
    fundo = float(np.median(np.asarray(f, dtype=float)))
    if fundo < config.FUNDO_NEGRO:
        return True
    if fundo > config.FUNDO_BRANCO:
        return False
    return assimetria(f) > 0


def corrigir_iluminacao(f, k=config.K_ILUMINACAO):
    """f̂ = 255 · min(1, f / b), onde b estima o fundo (luz, sombra e reflexo).

    O fundo é estimado em duas passadas de média k×k:
        b₁ = média(f)            ← a tinta escura puxa b₁ para baixo perto das letras
        b  = média(max(f, b₁))   ← troca a tinta por b₁ e tira a escrita da estimativa
    Com isso letras grossas não "clareiam" o próprio fundo e saem mais escuras.
    """
    f = np.asarray(f, dtype=float)
    if e_quadro_negro(f):
        f = 255 - f  # escrita clara em fundo escuro vira escrita escura em fundo claro
    b1 = media_local(f, k)
    b = media_local(np.maximum(f, b1), k)
    return 255 * np.minimum(1.0, f / (b + 1e-6))


def binarizar_adaptativo(f, m=config.M_BINARIZACAO, C=config.C_BINARIZACAO):
    """B(x,y) = 1 se f̂(x,y) < média_local_m×m(x,y) − C  (1 = escrita, 0 = fundo)."""
    return (f < media_local(f, m) - C).astype(np.uint8)


def mascara_obstaculo(f, fracao=config.JANELA_OBSTACULO, limiar=config.LIMIAR_OBSTACULO):
    """Pessoa ou objeto na frente de um quadro BRANCO: região grande e escura.

    A escrita é feita de traços finos; numa janela grande (lado/12) a média dela fica
    perto do branco do quadro. Uma pessoa continua escura mesmo depois da média:
        m = média_k×k(f),   obstáculo = { p : m(p) < limiar · P90(m) }
    onde P90(m) é o brilho do quadro limpo. Devolve a máscara (True = obstáculo).
    """
    f = np.asarray(f, dtype=float)
    k = max(41, (min(f.shape) // fracao) | 1)
    m = media_local(f, k)
    return m < limiar * np.percentile(m, 90)


# ---------------------------------------------------------------- cores das canetas

CORES_TINTA = {  # cor de cada classe no scan (fundo branco)
    "preto": (25, 25, 25), "azul": (30, 80, 200), "vermelho": (205, 40, 40),
    "verde": (20, 135, 60), "amarelo": (200, 130, 0),
}
MATIZ_CLASSE = [(0, "vermelho"), (55, "amarelo"), (130, "verde"), (220, "azul"), (360, "vermelho")]


def matiz(rgb):
    """Matiz (hue) em graus, 0–360, do modelo HSV:  ângulo da cor no círculo cromático."""
    rgb = np.asarray(rgb, dtype=float)
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    mx, mn = rgb.max(-1), rgb.min(-1)
    d = np.where(mx - mn == 0, 1, mx - mn)
    h = np.where(mx == r, (g - b) / d % 6, np.where(mx == g, (b - r) / d + 2, (r - g) / d + 4)) * 60
    return np.where(mx - mn == 0, 0.0, h)


def colorir_escrita(quadro_rgb, limpa, negro, k=config.K_ILUMINACAO):
    """Scan colorido: cada letra (componente do flood fill) recebe a cor da caneta que a escreveu.

    1. Quadro branco: absorção por canal d_c = 1 − f_c / b_c, com o fundo b_c em duas passadas de
       média k×k (como na correção de iluminação), para a luz da sala não virar "cor de caneta".
       Saturação s = (max d − min d) / max d. Quadro negro: a cor do próprio giz.
    2. Matiz da cor da tinta (modelo HSV).
    3. Cada letra recebe a mediana de s e o matiz médio dos seus pixels (voto do flood fill):
       s < SAT_MIN → preto; senão, a classe de matiz mais próxima.
    """
    from .segmentacao import rotular
    f = np.asarray(quadro_rgb, dtype=float)
    if negro:
        # giz: a cor é a do próprio traço (dividir pelo fundo verde puxaria o branco para o vermelho)
        cor = f
        sat = (f.max(-1) - f.min(-1)) / (f.max(-1) + 1e-6)
    else:
        # caneta: quanto de luz a tinta absorve em cada canal, d_c = 1 − f_c / b_c.
        # Preta absorve tudo por igual; azul absorve R e G, mas não B.
        d = np.empty_like(f)
        for c in range(3):
            b1 = media_local(f[..., c], k)
            d[..., c] = 1 - f[..., c] / (media_local(np.maximum(f[..., c], b1), k) + 1e-6)
        d = np.clip(d, 0, 1)
        sat = (d.max(-1) - d.min(-1)) / (d.max(-1) + 1e-6)
        cor = 1 - d                      # a cor que sobra (reflete) é a da caneta
    h = np.deg2rad(matiz(cor))

    R, L, _ = rotular(limpa)
    saida = np.full(f.shape, 255, np.uint8)
    if L == 0:
        return saida
    m = R > 0
    rot = R[m]
    cont = np.bincount(rot, minlength=L + 1).astype(float)
    cont[0] = 1
    s_med = np.bincount(rot, weights=sat[m], minlength=L + 1) / cont        # saturação média
    cx = np.bincount(rot, weights=np.cos(h[m]), minlength=L + 1)            # matiz médio (círculo)
    cy = np.bincount(rot, weights=np.sin(h[m]), minlength=L + 1)
    h_med = np.rad2deg(np.arctan2(cy, cx)) % 360

    paleta = np.zeros((L + 1, 3), np.uint8)
    for i in range(1, L + 1):
        if s_med[i] < (config.SAT_MIN_GIZ if negro else config.SAT_MIN):
            nome = "preto"
        else:
            nome = min(MATIZ_CLASSE, key=lambda x: abs(x[0] - h_med[i]))[1]
        paleta[i] = CORES_TINTA[nome]
    saida[m] = paleta[rot]
    return saida


# ---------------------------------------------------------------- versão realçada (fiel à foto)

def realcar(quadro_rgb, negro, k=config.K_ILUMINACAO, gama=getattr(config, "GAMA_REALCE", 1.6)):
    """Quadro como um scanner: fundo branco, tinta escura, com os tons e as cores da foto.

    Por canal c:  n_c = min(1, f_c / b_c), com o fundo b_c em duas passadas de média k×k
    (a mesma correção de iluminação, feita em R, G e B). O fundo vira 1 (branco) e a tinta
    fica abaixo de 1. Depois, esticamento de contraste (o 1% mais escuro vira 0) e a curva n^γ
    (γ > 1), que escurecem a tinta sem mexer no branco.
    No quadro negro a foto é invertida antes (giz claro vira tinta escura).
    """
    f = np.asarray(quadro_rgb, dtype=float)
    if negro:
        f = 255 - f
    n = np.empty_like(f)
    for c in range(3):
        b1 = media_local(f[..., c], k)
        b = media_local(np.maximum(f[..., c], b1), k)
        n[..., c] = np.minimum(1.0, f[..., c] / (b + 1e-6))
    if negro:  # giz quase sempre branco: o realce sai em tons de cinza
        n[:] = n.mean(-1, keepdims=True)
    # esticamento de contraste: o 1% mais escuro vira preto e o resto se espalha até o branco
    lo = np.percentile(n.mean(-1), 1)
    n = np.clip((n - lo) / max(1e-6, 1 - lo), 0, 1)
    return (255 * n ** gama).astype(np.uint8)
