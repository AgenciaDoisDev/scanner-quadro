"""Confere as implementações próprias contra as funções equivalentes do OpenCV.

Rodar com:  python -m pytest -q
"""
import cv2
import numpy as np
import pytest

from scanner.geometria import homografia, ordenar_cantos, resolver_gauss, warp_inverso
from scanner.preprocessamento import GAUSS_3x3, SOBEL_X, convolucao, media_local, sobel
from scanner.segmentacao import rotular

RNG = np.random.default_rng(0)


def imagem_teste(alt=60, larg=80):
    return RNG.integers(0, 256, (alt, larg)).astype(float)


def test_convolucao_igual_opencv():
    f = imagem_teste()
    for w in (GAUSS_3x3, SOBEL_X):
        # filter2D faz correlação; a convolução equivale à correlação com a máscara girada 180°
        ref = cv2.filter2D(f, -1, np.flip(w), borderType=cv2.BORDER_REPLICATE)
        assert np.allclose(convolucao(f, w), ref, atol=1e-9)


def test_sobel_separavel_igual_ao_completo():
    f = imagem_teste()
    gx = convolucao(f, SOBEL_X)
    gy = convolucao(f, SOBEL_X.T)
    assert np.allclose(sobel(f), np.hypot(gx, gy), atol=1e-9)


@pytest.mark.parametrize("k", [3, 25, 41])
def test_media_local_igual_blur(k):
    f = imagem_teste(120, 150)
    ref = cv2.blur(f, (k, k), borderType=cv2.BORDER_REPLICATE)
    assert np.allclose(media_local(f, k), ref, atol=1e-6)


def test_gauss_resolve_sistema():
    A = RNG.normal(size=(8, 8))
    b = RNG.normal(size=8)
    assert np.allclose(resolver_gauss(A, b), np.linalg.solve(A, b), atol=1e-9)


def test_gauss_detecta_singular():
    with pytest.raises(ValueError):
        resolver_gauss(np.zeros((3, 3)), np.ones(3))


def test_homografia_igual_opencv():
    origem = np.array([[230, 170], [1420, 260], [1350, 1060], [180, 960]], float)
    destino = np.array([[0, 0], [1199, 0], [1199, 799], [0, 799]], float)
    ref = cv2.getPerspectiveTransform(origem.astype(np.float32), destino.astype(np.float32))
    assert np.allclose(homografia(origem, destino), ref, atol=1e-6)


def test_homografia_leva_cantos_nos_cantos():
    origem = np.array([[10, 20], [300, 15], [320, 210], [5, 190]], float)
    destino = np.array([[0, 0], [299, 0], [299, 199], [0, 199]], float)
    H = homografia(origem, destino)
    for (x, y), (xd, yd) in zip(origem, destino):
        xw, yw, w = H @ [x, y, 1]
        assert abs(xw / w - xd) < 1e-6 and abs(yw / w - yd) < 1e-6


def test_warp_proximo_do_opencv():
    f = cv2.GaussianBlur(imagem_teste(200, 300), (9, 9), 3)
    origem = np.array([[20, 15], [280, 30], [270, 190], [10, 180]], float)
    destino = np.array([[0, 0], [249, 0], [249, 159], [0, 159]], float)
    H = homografia(origem, destino)
    nosso = warp_inverso(f, H, 250, 160)
    ref = cv2.warpPerspective(f, H, (250, 160), flags=cv2.INTER_LINEAR)
    miolo = (slice(5, -5), slice(5, -5))
    assert np.abs(nosso[miolo] - ref[miolo]).mean() < 0.5


def test_ordenar_cantos():
    p = [[300, 10], [5, 190], [10, 20], [320, 210]]
    assert ordenar_cantos(p).tolist() == [[10, 20], [300, 10], [320, 210], [5, 190]]


def test_rotulacao_conta_igual_opencv():
    B = (RNG.random((90, 120)) > 0.6).astype(np.uint8)
    R, L, areas = rotular(B)
    n_ref, R_ref = cv2.connectedComponents(B, connectivity=4)
    assert L == n_ref - 1
    assert areas[1:].sum() == B.sum()       # todo pixel de escrita recebeu rótulo
    assert np.all((R > 0) == (B == 1))


def test_flood_fill_custo_4n_mais_1():
    """Teorema 3: n pixels marcados → 4n + 1 chamadas de FF."""
    from scanner import segmentacao
    B = np.zeros((20, 20), np.uint8)
    B[5:10, 3:12] = 1                        # n = 45
    chamadas = 0
    Bl = B.ravel().tolist()
    R = [0] * len(Bl)
    pilha = [5 * 20 + 3]
    while pilha:                             # mesmo laço de flood_fill, contando as chamadas
        p = pilha.pop()
        chamadas += 1
        if p < 0 or p >= len(Bl) or Bl[p] == 0 or R[p] != 0:
            continue
        R[p] = 1
        x = p % 20
        pilha += [p + 20, p - 20, p + 1 if x + 1 < 20 else -1, p - 1 if x > 0 else -1]
    assert chamadas == 4 * 45 + 1
    assert segmentacao.flood_fill(Bl, 5 * 20 + 3, 2, [0] * len(Bl), 20) == 45


# ---------------------------------------------------------------- limpeza, blocos e iluminação

def test_media_local_retangular_igual_blur():
    """Janela kh×kw (usada na dilatação dos blocos) igual ao cv2.blur."""
    f = RNG.random((60, 80)) * 255
    ref = cv2.blur(f, (21, 9), borderType=cv2.BORDER_REPLICATE)   # OpenCV: (largura, altura)
    assert np.abs(media_local(f, (9, 21)) - ref).max() < 1e-9


def test_limpeza_mantem_pingo_e_tira_mancha_isolada():
    from scanner.segmentacao import limpar_manchas
    B = np.zeros((200, 200), np.uint8)
    B[100:130, 60:64] = 1          # haste do "i" (120 px): forte
    B[92:95, 61:63] = 1            # pingo do "i" (6 px), 5 px acima: fica
    B[40:43, 150:153] = 1          # mancha de 9 px, longe de tudo: sai
    B[170, 100] = 1                # poeira de 1 px: sai
    limpa, L, removidas, forte = limpar_manchas(B)
    assert L == 4 and removidas == 2
    assert limpa[92:95, 61:63].all() and limpa[100:130, 60:64].all()
    assert not limpa[40:43, 150:153].any() and limpa[170, 100] == 0
    assert forte.sum() == 120


def test_iluminacao_tira_sombra():
    """Fundo com sombra em degradê: depois da correção o fundo fica uniforme (≈ 255)
    e a escrita continua escura."""
    from scanner.realce import corrigir_iluminacao
    x = np.linspace(0, 1, 300)
    f = np.tile(120 + 110 * x, (200, 1))          # sombra: 120 à esquerda, 230 à direita
    f[90:96, 20:280] *= 0.3                       # traço de caneta atravessando a sombra
    g = corrigir_iluminacao(f)
    fundo = np.r_[g[:80].ravel(), g[110:].ravel()]
    assert fundo.min() > 240
    assert g[90:96, 30:270].max() < 120


def test_quadro_negro_pela_assimetria():
    from scanner.realce import e_quadro_negro
    branco = np.full((200, 300), 220.0)
    branco[50:150:10, 30:270] = 30          # escrita escura em fundo claro
    assert not e_quadro_negro(branco)
    assert e_quadro_negro(255 - branco)     # giz claro em fundo escuro
    # quadro verde iluminado: fundo em 120 (média > 100, a regra antiga errava), giz em 250
    verde_iluminado = np.where(branco > 100, 120.0, 250.0)
    assert verde_iluminado.mean() > 100 and e_quadro_negro(verde_iluminado)


# ---------------------------------------------------------------- cantos marcados errado

@pytest.mark.parametrize("cantos", [
    [(500, 500)] * 4,                                   # 4 cliques no mesmo ponto
    [(100, 100), (300, 300), (500, 500), (700, 700)],   # 4 cliques na mesma reta
    [(500, 500), (503, 500), (503, 503), (500, 503)],   # quadro de 3 px
])
def test_cantos_invalidos_viram_aviso(cantos):
    """Cantos alinhados (det A = 0) ou quadro minúsculo: erro claro, não um travamento."""
    from scanner.pipeline import CantosInvalidos, processar_foto
    rgb = np.full((600, 800, 3), 200, np.uint8)
    with pytest.raises(CantosInvalidos):
        processar_foto(rgb, cantos=np.array(cantos, float), usar_ia=False)


def test_pessoa_na_frente_e_apagada_e_escrita_fica():
    """Quadro branco com linhas de escrita finas e um 'corpo' grande e escuro na frente."""
    from scanner.pipeline import processar_foto
    q = np.full((600, 900), 225.0)
    for y in range(80, 520, 60):
        q[y:y + 3, 60:500] = 40                       # escrita: traços finos
    q[150:600, 600:820] = 50                          # pessoa: região grande e escura
    rgb = np.repeat(q[..., None], 3, axis=2).astype(np.uint8)
    com = processar_foto(rgb, usar_ia=False)
    sem = processar_foto(rgb, usar_ia=False, apagar_obstaculos=False)
    assert sem["limpa"][150:600, 600:820].sum() > 0   # sem a regra, a pessoa aparece
    assert com["limpa"][170:580, 620:800].sum() == 0  # com a regra, some
    assert com["limpa"][:, 60:500].sum() == sem["limpa"][:, 60:500].sum()  # escrita intacta


# ---------------------------------------------------------------- cantos sugeridos (Hough)

def test_hough_reta_mais_votada_igual_opencv():
    """A reta mais votada do nosso acumulador é a mesma do cv2.HoughLines."""
    from scanner.cantos import hough, melhores_retas
    B = np.zeros((200, 300), np.uint8)
    cv2.line(B, (20, 40), (280, 70), 1, 1)
    acc, thetas, diag = hough(B)
    nossa = melhores_retas(acc, thetas, diag, 1, horizontal=True)[0]
    ref = cv2.HoughLines(B * 255, 1, np.pi / 180, 50)[0][0]
    assert abs(nossa[0] - ref[0]) <= 1.5 and abs(nossa[1] - ref[1]) <= np.radians(1.01)


def test_intersecao_de_retas_por_gauss():
    from scanner.cantos import intersecao
    r1, r2 = (100.0, np.radians(80)), (50.0, np.radians(5))
    A = np.array([[np.cos(r1[1]), np.sin(r1[1])], [np.cos(r2[1]), np.sin(r2[1])]])
    assert np.allclose(intersecao(r1, r2), np.linalg.solve(A, [r1[0], r2[0]]))
    assert intersecao(r1, (30.0, r1[1])) is None   # paralelas: det A = 0


def test_sugere_cantos_de_quadro_desenhado():
    """Quadro branco torto sobre uma parede, com escrita e uma 'pessoa' na frente."""
    from scanner.cantos import sugerir_cantos
    img = np.full((600, 800), 110, np.uint8)
    cantos = np.array([[120, 90], [690, 120], [670, 500], [100, 470]])
    cv2.fillPoly(img, [cantos.astype(np.int32)], 225)
    for y in range(160, 420, 50):
        cv2.line(img, (180, y), (560, y + 10), 40, 3)
    cv2.rectangle(img, (380, 300), (470, 599), 30, -1)
    achados = sugerir_cantos(img.astype(float))
    assert achados is not None and np.abs(achados - cantos).max() <= 8


# ---------------------------------------------------------------- cores das canetas

def test_matiz_igual_opencv():
    from scanner.realce import matiz
    rgb = (RNG.random((40, 40, 3)) * 255).astype(np.uint8)
    ref = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV_FULL)[..., 0].astype(float) * 360 / 256
    dif = np.abs((matiz(rgb) - ref + 180) % 360 - 180)
    assert dif.max() < 1.5   # o OpenCV guarda o matiz em 256 passos (1,4°)


def test_cada_letra_recebe_a_cor_da_caneta():
    """Quadro branco com luz amarelada: traços preto, azul e vermelho."""
    from scanner.realce import CORES_TINTA, colorir_escrita
    q = np.zeros((200, 300, 3)); q[:] = (235, 225, 195)           # fundo amarelado (luz da sala)
    limpa = np.zeros((200, 300), np.uint8)
    for y, cor in ((40, (40, 38, 35)), (100, (40, 60, 170)), (160, (190, 45, 45))):
        q[y:y + 6, 40:260] = cor; limpa[y:y + 6, 40:260] = 1
    saida = colorir_escrita(q.astype(np.uint8), limpa, negro=False)
    assert tuple(saida[42, 150]) == CORES_TINTA["preto"]
    assert tuple(saida[102, 150]) == CORES_TINTA["azul"]
    assert tuple(saida[162, 150]) == CORES_TINTA["vermelho"]
    assert tuple(saida[10, 10]) == (255, 255, 255)


def test_tipo_de_quadro_pelo_fundo():
    """Fundo claro = branco, fundo escuro = negro, mesmo com uma faixa de parede na borda."""
    from scanner.realce import e_quadro_negro
    verde = np.full((300, 600), 105.0); verde[40:260:30, 50:550] = 230   # giz claro, quadro iluminado
    verde[280:] = 150                                                    # faixa de parede clara embaixo
    assert e_quadro_negro(verde)
    branco = np.full((300, 600), 215.0); branco[40:260:30, 50:550] = 40
    branco[:25] = 90                                                     # sombra no topo
    assert not e_quadro_negro(branco)


def test_realce_deixa_fundo_branco_e_mantem_a_cor():
    """Fundo com sombra em degradê e um traço azul: o fundo vira branco e o traço continua azul."""
    from scanner.realce import realcar
    x = np.linspace(0, 1, 300)
    q = np.zeros((200, 300, 3)); q[:] = (120 + 110 * x)[None, :, None]          # sombra à esquerda
    q[95:101, 20:280] = q[95:101, 20:280] * np.array([0.25, 0.4, 0.95])          # caneta azul
    r = realcar(q.astype(np.uint8), negro=False)
    assert r[:80].min() > 225 and r[120:].min() > 225                           # fundo branco dos dois lados
    tinta = r[96:100, 30:270].reshape(-1, 3).mean(0)
    assert tinta[2] > tinta[0] + 60 and tinta.mean() < 170                       # azul e escuro


def test_sugere_cantos_em_foto_colorida():
    """Quadro branco numa parede amarela clara, com um armário marrom embaixo."""
    from scanner.cantos import sugerir_cantos
    img = np.zeros((600, 800, 3), np.uint8); img[:] = (225, 205, 120)          # parede amarela
    cantos = np.array([[150, 100], [660, 120], [650, 430], [140, 410]])
    cv2.fillPoly(img, [cantos.astype(np.int32)], (232, 232, 228))
    cv2.polylines(img, [cantos.astype(np.int32)], True, (90, 90, 90), 4)      # moldura
    for y in range(160, 380, 45):
        cv2.line(img, (200, y), (560, y + 6), (30, 60, 160), 3)               # escrita azul
    img[470:] = (110, 70, 40)                                                 # armário
    achados = sugerir_cantos(img)
    assert achados is not None and np.abs(achados - cantos).max() <= 10
