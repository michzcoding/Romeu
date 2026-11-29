"""
ROMEU: RUMO A CASA  (versao plataforma estilo Mario)
Um lulu da pomerania branco pula de predio em predio, coleta dog treats,
desvia de passaros e precisa chegar na sacada para entrar em casa.

Controles:
    SETAS ou A / D         - andar
    ESPACO, SETA CIMA ou W - pular (segure para pular mais alto)
    F ou Z                 - soltar fogo (depois de pegar o treat especial dourado)
    ENTER                  - jogar / continuar
    ESC                    - voltar ao menu / sair

Regras:
    - Colete 60 dog treats (existem 110 no mapa).
    - Treat dourado = poder de fogo (como a flor de fogo do Mario). Fogo queima passaros.
    - Pule EM CIMA de um passaro para derruba-lo (como no Mario).
    - Passaros tiram o fogo (ou uma vida, se voce nao tiver fogo).
    - Cair do predio = perde 1 vida e volta ao INICIO DO BAIRRO (fase) atual.
    - Sem vidas = recomeca o jogo do inicio.
    - Chegue na sacada do ultimo predio e entre pela porta (so abre com treats suficientes).

Assets opcionais (se nao existirem, tudo e desenhado por codigo):
    imagens/romeu.png
    sons/pulo.wav, treat.wav, dano.wav, queda.wav, vitoria.wav, fogo.wav, musica.mp3
"""
import math
import os
import random
import sys

import pygame

# ----------------------------------------------------------------------------
# CONFIGURACOES (mexa aqui para ajustar dificuldade e duracao)
# ----------------------------------------------------------------------------
LARGURA, ALTURA, FPS = 800, 600, 60

VEL_MAX = 4.6                # velocidade maxima de corrida
ACEL = 0.55                  # aceleracao ao apertar as setas
ATRITO = 0.65                # freio ao soltar as setas
FORCA_PULO = -11.2
G_SEGURANDO = 0.40           # gravidade subindo com o botao apertado (pulo alto)
G_NORMAL = 0.78
VIDAS_INICIAIS = 5
INVUL_FRAMES = 100           # tempo de invencibilidade depois de levar dano
JOGADOR_L, JOGADOR_A = 30, 40

TREATS_NECESSARIOS = 60      # treats para a porta abrir (no mapa existem 110)
TAM_BAIRRO = 12000           # pixels por bairro (aumente para jogo mais longo)
FOGO_RECARGA = 18            # frames entre uma bola de fogo e outra
FOGO_MAX_BOLAS = 3           # bolas de fogo simultaneas na tela

BAIRROS = [
    dict(nome="Centro", ceu=(120, 190, 255), predio=(95, 105, 140),
         fundo=(150, 178, 215), vao=(60, 95), passaros=0.55, extra=0.15, rapidez=1.0, mergulho=0.0,
         noite=False, astro=(255, 240, 150)),
    dict(nome="Zona Industrial", ceu=(255, 170, 110), predio=(120, 85, 90),
         fundo=(200, 130, 120), vao=(70, 110), passaros=0.70, extra=0.25, rapidez=1.15, mergulho=0.15,
         noite=False, astro=(255, 210, 120)),
    dict(nome="Madrugada", ceu=(25, 30, 70), predio=(55, 60, 95),
         fundo=(40, 45, 85), vao=(80, 125), passaros=0.80, extra=0.35, rapidez=1.30, mergulho=0.25,
         noite=True, astro=(235, 235, 250)),
    dict(nome="Zona Sul", ceu=(110, 215, 225), predio=(70, 120, 130),
         fundo=(130, 190, 195), vao=(90, 135), passaros=0.90, extra=0.45, rapidez=1.45, mergulho=0.35,
         noite=False, astro=(255, 250, 200)),
    dict(nome="Vila do Romeu", ceu=(255, 195, 215), predio=(150, 100, 130),
         fundo=(215, 150, 180), vao=(100, 150), passaros=1.00, extra=0.55, rapidez=1.60, mergulho=0.45,
         noite=False, astro=(255, 245, 190)),
]


# ----------------------------------------------------------------------------
# CAMINHOS (relativos a pasta do jogo: funciona no .py e no .exe)
# ----------------------------------------------------------------------------
def pasta_base():
    if getattr(sys, "frozen", False):          # rodando como .exe
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


def caminho(*partes):
    return os.path.join(pasta_base(), *partes)


# ----------------------------------------------------------------------------
# MUNDO
# ----------------------------------------------------------------------------
def gerar_mundo():
    """Gera predios, caixas d'agua, passaros, treats e o predio final.
    Semente fixa: o mapa e sempre o mesmo."""
    rng = random.Random(2026)
    predios, blocos, passaros, treats = [], [], [], []

    y = 440
    inicio = pygame.Rect(-400, y, 1100, ALTURA - y)
    predios.append(dict(rect=inicio, caixa=None))
    blocos.append(dict(rect=inicio, oneway=False))
    x = inicio.right

    def novo_passaro(cfg, x0, y0, amp, tipo="patrulha"):
        vel = (0.025 + rng.random() * 0.015) * cfg["rapidez"]
        return dict(tipo=tipo, estado="voo", x0=x0, y0=y0, amp=amp,
                    ang=rng.random() * 6.28, vel=vel, cx=x0, cy=y0, dir=1,
                    timer=0, recarga=60, alvo=(x0, y0))

    for b, cfg in enumerate(BAIRROS):
        fim = (b + 1) * TAM_BAIRRO
        slots_predio, slots_vao, passaros_vao = [], [], {}
        while x < fim:
            vao = rng.randint(*cfg["vao"])
            y_ant = y
            y = max(330, min(480, y + rng.randint(-50, 50)))
            slots_vao.append((x + vao / 2, min(y, y_ant) - 105))
            if rng.random() < cfg["passaros"] * 0.6:
                passaros_vao[len(slots_vao) - 1] = novo_passaro(
                    cfg, x + vao / 2, min(y, y_ant) - 85, 40)
            x += vao

            w = rng.randint(240, 420)
            r = pygame.Rect(x, y, w, ALTURA - y)
            caixa = None
            if rng.random() < 0.3:
                ox = rng.randint(x + 90, x + w - 140)
                caixa = pygame.Rect(ox, y - 42, 46, 42)
                blocos.append(dict(rect=caixa, oneway=False))
            predios.append(dict(rect=r, caixa=caixa))
            blocos.append(dict(rect=r, oneway=False))
            slots_predio.append((r, caixa))

            # passaros no telhado: quanto mais longe, mais e mais rapidos
            if rng.random() < cfg["passaros"]:
                lim = min(90, (w - 120) // 2)
                alto = rng.random() < 0.5
                if rng.random() < cfg["mergulho"]:       # passaro que mergulha
                    passaros.append(novo_passaro(cfg, x + w / 2, y - 125, lim, "mergulho"))
                else:
                    passaros.append(novo_passaro(cfg, x + w / 2, y - (80 if alto else 34), lim))
                if w >= 300 and rng.random() < cfg["extra"]:   # segundo passaro
                    passaros.append(novo_passaro(cfg, x + w / 2, y - (34 if alto else 80), lim))
            x += w

        # treats: 8 pares nos telhados, 4 arriscados sobre os vaos, 2 de fogo
        n = len(slots_predio)
        for k in range(8):
            r, caixa = slots_predio[int((k + 0.5) * n / 8)]
            cx, cy = r.centerx - 18, r.top - 36
            if caixa is not None and abs(caixa.centerx - r.centerx) < 70:
                cy = r.top - 42 - 34
            for dx in (0, 36):
                treats.append(dict(x=cx + dx, y=cy, viva=True, tipo="normal", bairro=b))
        for frac in (0.15, 0.62):
            r, caixa = slots_predio[int(frac * n)]
            treats.append(dict(x=r.left + 60, y=r.top - 40, viva=True, tipo="fogo", bairro=b))
        usados = set()
        mv = len(slots_vao)
        for k in range(4):
            i = int((k + 0.5) * mv / 4)
            usados.add(i)
            gx, gy = slots_vao[i]
            treats.append(dict(x=gx, y=gy, viva=True, tipo="normal", bairro=b))
        for i, p in passaros_vao.items():
            if i not in usados:
                passaros.append(p)

    # ---- predio final: roof + escada de sacadas + porta ----
    x += 90
    fx = x
    final = pygame.Rect(fx, 440, 1100, ALTURA - 440)
    predios.append(dict(rect=final, caixa=None))
    blocos.append(dict(rect=final, oneway=False))
    blocos.append(dict(rect=pygame.Rect(fx + 1100, 0, 40, ALTURA), oneway=False))  # parede
    sacadas = []
    for px, py, pw in ((fx + 250, 370, 100), (fx + 400, 300, 100),
                       (fx + 550, 230, 100), (fx + 700, 160, 260)):
        r = pygame.Rect(px, py, pw, 14)
        sacadas.append(r)
        blocos.append(dict(rect=r, oneway=True))
    porta = pygame.Rect(fx + 830, 90, 40, 70)
    fachada = pygame.Rect(fx + 680, 40, 300, 400)

    # fundo em parallax
    fundo = [(i * 100 + rng.randint(0, 40), rng.randint(60, 110), rng.randint(100, 260))
             for i in range(17)]
    estrelas = [(rng.randint(0, LARGURA), rng.randint(0, 300), rng.randint(1, 2))
                for _ in range(50)]

    return dict(predios=predios, blocos=blocos, passaros=passaros, treats=treats,
                sacadas=sacadas, porta=porta, fachada=fachada, fx=fx,
                fundo=fundo, estrelas=estrelas)


def rect_passaro(p):
    return pygame.Rect(int(p["cx"]) - 15, int(p["cy"]) - 9, 30, 18)


def atualizar_passaro(p, jx, jy):
    """Movimento dos passaros. jx, jy = posicao do Romeu (pes).
    tipo "patrulha": vai e volta. tipo "mergulho": avisa e se joga no Romeu."""
    if p["estado"] == "morto":                      # caindo, queimado
        p["timer"] -= 1
        p["cy"] += 5
        return
    if p["estado"] in ("voo", "aviso", "volta"):
        p["ang"] += p["vel"]
    px = p["x0"] + p["amp"] * math.sin(p["ang"])
    py = p["y0"] + 8 * math.sin(p["ang"] * 2.3)
    if p["estado"] == "voo":
        p["cx"], p["cy"] = px, py
        p["dir"] = 1 if math.cos(p["ang"]) > 0 else -1
        p["recarga"] = max(0, p["recarga"] - 1)
        if (p["tipo"] == "mergulho" and p["recarga"] == 0
                and abs(p["cx"] - jx) < 220 and jy - p["cy"] > 20):
            p["estado"] = "aviso"                   # treme 25 frames antes de mergulhar
            p["timer"] = 25
    elif p["estado"] == "aviso":
        p["cx"], p["cy"] = px + (p["timer"] % 4 - 2), py
        p["dir"] = 1 if jx > p["cx"] else -1
        p["timer"] -= 1
        if p["timer"] <= 0:
            p["estado"] = "mergulho"
            p["alvo"] = (jx, jy - 20)               # mira onde o Romeu estava
            p["timer"] = 0
    elif p["estado"] == "mergulho":
        dx, dy = p["alvo"][0] - p["cx"], p["alvo"][1] - p["cy"]
        dist = math.hypot(dx, dy) or 1.0
        p["cx"] += dx / dist * 5.5
        p["cy"] += dy / dist * 5.5
        p["dir"] = 1 if dx > 0 else -1
        p["timer"] += 1
        if dist < 8 or p["timer"] > 45:
            p["estado"] = "volta"
    elif p["estado"] == "volta":
        dx, dy = px - p["cx"], py - p["cy"]
        dist = math.hypot(dx, dy) or 1.0
        if dist < 8:
            p["estado"] = "voo"
            p["recarga"] = 120
        else:
            p["cx"] += dx / dist * 4
            p["cy"] += dy / dist * 4


# ----------------------------------------------------------------------------
# CORES / PALETA POR BAIRRO
# ----------------------------------------------------------------------------
def mistura(a, b, f):
    return tuple(int(a[i] + (b[i] - a[i]) * f) for i in range(3))


def paleta(x):
    t = max(0.0, x) / TAM_BAIRRO
    ult = len(BAIRROS) - 1
    i = min(int(t), ult)
    j = min(i + 1, ult)
    f = t - int(t)
    k = 0.0 if (f < 0.85 or i == ult) else (f - 0.85) / 0.15
    a, b = BAIRROS[i], BAIRROS[j]
    return dict(ceu=mistura(a["ceu"], b["ceu"], k),
                predio=mistura(a["predio"], b["predio"], k),
                fundo=mistura(a["fundo"], b["fundo"], k),
                noite=a["noite"] if k < 0.5 else b["noite"],
                astro=a["astro"], idx=i)


# ----------------------------------------------------------------------------
# DESENHO
# ----------------------------------------------------------------------------
def texto(tela, msg, fonte, cor, pos, centro=False, sombra=True):
    img = fonte.render(msg, True, cor)
    r = img.get_rect()
    if centro:
        r.center = pos
    else:
        r.topleft = pos
    if sombra:
        tela.blit(fonte.render(msg, True, (0, 0, 0)), r.move(2, 2))
    tela.blit(img, r)


def pelo(tela, cx, cy, r):
    """Bola de pelo branca com contorno cinza (aparece no ceu claro)."""
    pygame.draw.circle(tela, (190, 190, 200), (cx, cy), r + 2)
    pygame.draw.circle(tela, (255, 255, 255), (cx, cy), r)


def coracao(tela, x, y, s, cor):
    pygame.draw.circle(tela, cor, (x - s // 2, y), s // 2)
    pygame.draw.circle(tela, cor, (x + s // 2, y), s // 2)
    pygame.draw.polygon(tela, cor, [(x - s, y + 2), (x + s, y + 2), (x, y + s + 4)])


def desenhar_romeu(tela, x, y, t, no_ar, andando, comendo):
    """Romeu olhando para a direita. x = centro, y = pes."""
    corre = 0 if (no_ar or not andando) else math.sin(t * 0.5) * 5
    for dx, off in ((-14, corre), (-4, -corre), (8, corre), (16, -corre)):
        py = y - 8 + (-6 if no_ar else 0)
        pygame.draw.rect(tela, (255, 255, 255), (x + dx - 3, py + off * 0.4, 7, 10), border_radius=3)
        pygame.draw.rect(tela, (190, 190, 200), (x + dx - 3, py + off * 0.4, 7, 10), 1, border_radius=3)
    pelo(tela, x - 24, y - 36 + int(math.sin(t * 0.3) * 2), 11)       # rabo
    pelo(tela, x - 4, y - 22, 17)                                     # corpo
    pelo(tela, x + 6, y - 24, 15)
    for ex in (x + 8, x + 22):                                        # orelhas
        pygame.draw.polygon(tela, (190, 190, 200), [(ex - 7, y - 50), (ex + 1, y - 66), (ex + 8, y - 50)])
        pygame.draw.polygon(tela, (255, 255, 255), [(ex - 5, y - 51), (ex + 1, y - 63), (ex + 6, y - 51)])
        pygame.draw.polygon(tela, (255, 190, 200), [(ex - 2, y - 52), (ex + 1, y - 59), (ex + 3, y - 52)])
    for ox, oy in ((-6, 2), (6, 2), (0, -4), (0, 5)):                 # franja
        pelo(tela, x + 17 + ox, y - 38 + oy, 10)
    pelo(tela, x + 17, y - 38, 13)
    pygame.draw.circle(tela, (30, 30, 30), (x + 29, y - 36), 4)       # focinho
    pygame.draw.circle(tela, (30, 30, 30), (x + 22, y - 42), 3)       # olho
    pygame.draw.circle(tela, (255, 255, 255), (x + 23, y - 43), 1)
    if comendo > 0:
        pygame.draw.ellipse(tela, (255, 110, 140), (x + 24, y - 32, 8, 10))


def romeu_surf(t, no_ar, andando, comendo, imagem, esquerda):
    """Devolve (superficie, ancora_x, ancora_y) do Romeu ja virado."""
    if imagem is not None:
        s = imagem
        ax, ay = s.get_width() // 2, s.get_height()
    else:
        s = pygame.Surface((120, 110), pygame.SRCALPHA)
        desenhar_romeu(s, 60, 98, t, no_ar, andando, comendo)
        ax, ay = 60, 98
    if esquerda:
        s = pygame.transform.flip(s, True, False)
    return s, ax, ay


def desenhar_predio(tela, d, cam, cor, noite):
    p = d["rect"]
    r = p.move(-cam, 0)
    if r.right < 0 or r.left > LARGURA:
        return
    pygame.draw.rect(tela, cor, r)
    escuro = tuple(max(0, c - 40) for c in cor)
    pygame.draw.rect(tela, escuro, (r.x, r.y, r.w, 8))
    for wy in range(p.y + 26, ALTURA, 38):
        for wxm in range(p.x + 18, p.right - 24, 32):
            acesa = (wxm * 7 + wy * 3) % (3 if noite else 5) != 0
            c = (255, 230, 140) if acesa else (55, 65, 85)
            pygame.draw.rect(tela, c, (wxm - cam, wy, 14, 20))
    cx = d["caixa"]
    if cx is not None:           # caixa d'agua (bloco solido)
        c = cx.move(-cam, 0)
        pygame.draw.rect(tela, (80, 60, 45), (c.x + 6, c.bottom - 8, 6, 8))
        pygame.draw.rect(tela, (80, 60, 45), (c.right - 12, c.bottom - 8, 6, 8))
        pygame.draw.rect(tela, (120, 90, 70), (c.x, c.y + 6, c.w, c.h - 12), border_radius=4)
        pygame.draw.rect(tela, (80, 60, 45), (c.x - 3, c.y, c.w + 6, 8), border_radius=3)


def desenhar_final(tela, m, cam, porta_aberta, t):
    fx = m["fx"] - cam
    if fx > LARGURA + 100 or fx < -1400:
        return
    f = m["fachada"].move(-cam, 0)
    pygame.draw.rect(tela, (205, 175, 140), f)
    pygame.draw.rect(tela, (160, 120, 90), (f.x - 6, f.y - 6, f.w + 12, 10))
    for wy in (280, 360):
        for wx in range(f.x + 20, f.right - 40, 70):
            pygame.draw.rect(tela, (150, 210, 255), (wx, wy, 34, 40))
    for s in m["sacadas"]:                    # sacadas (plataformas)
        r = s.move(-cam, 0)
        pygame.draw.rect(tela, (90, 85, 95), r)
        for rx in range(r.x + 6, r.right, 14):
            pygame.draw.line(tela, (60, 58, 70), (rx, r.y), (rx, r.y - 22), 2)
        pygame.draw.line(tela, (60, 58, 70), (r.x, r.y - 22), (r.right, r.y - 22), 3)
    d = m["porta"].move(-cam, 0)               # porta
    if porta_aberta:
        pygame.draw.rect(tela, (255, 220, 140), d)
        pygame.draw.rect(tela, (120, 70, 40), (d.x - 14, d.y, 14, d.h))
    else:
        pygame.draw.rect(tela, (120, 70, 40), d)
        pygame.draw.circle(tela, (240, 200, 60), (d.right - 8, d.centery), 3)
    pygame.draw.rect(tela, (240, 220, 120), (d.centerx - 40, d.y - 34, 80, 22), border_radius=5)
    coracao(tela, d.centerx, d.y - 26 + int(math.sin(t * 0.1) * 2), 8, (235, 60, 90))


def desenhar_fundo(tela, m, cam, pal):
    tela.fill(pal["ceu"])
    if pal["noite"]:
        for ex, ey, er in m["estrelas"]:
            pygame.draw.circle(tela, (255, 255, 255), (int((ex - cam * 0.05) % LARGURA), ey), er)
    pygame.draw.circle(tela, pal["astro"], (650, 90), 38)
    for bx, bw, bh in m["fundo"]:
        sx = (bx - cam * 0.3) % 1700 - 100
        pygame.draw.rect(tela, pal["fundo"], (sx, ALTURA - bh - 60, bw, bh + 60))


def desenhar_treat(tela, tr, cam, t):
    x = int(tr["x"] - cam)
    if x < -30 or x > LARGURA + 30:
        return
    y = int(tr["y"] + math.sin(t * 0.1 + tr["x"] * 0.05) * 4)
    especial = tr.get("tipo") == "fogo"
    cores = (((170, 110, 0), 1), ((255, 205, 60), 0)) if especial else \
            (((150, 100, 50), 1), ((230, 185, 110), 0))
    for cor, e in cores:
        pygame.draw.rect(tela, cor, (x - 10 - e, y - 4 - e, 20 + 2 * e, 8 + 2 * e))
        for dx, dy in ((-10, -4), (-10, 4), (10, -4), (10, 4)):
            pygame.draw.circle(tela, cor, (x + dx, y + dy), 4 + e)
    pygame.draw.line(tela, (255, 245, 200) if especial else (255, 230, 170),
                     (x - 6, y - 1), (x + 6, y - 1), 2)
    if especial:                                    # chama em cima do treat
        h = 20 + int(math.sin(t * 0.3) * 3)
        pygame.draw.polygon(tela, (255, 110, 30), [(x - 7, y - 8), (x, y - h - 4), (x + 7, y - 8)])
        pygame.draw.polygon(tela, (255, 220, 70), [(x - 3, y - 8), (x, y - h + 4), (x + 3, y - 8)])


def desenhar_passaro(tela, p, cam, t):
    x = int(p["cx"] - cam)
    y = int(p["cy"])
    if x < -40 or x > LARGURA + 40:
        return
    d = p["dir"]
    morto = p["estado"] == "morto"
    cor = (120, 50, 40) if morto else ((150, 40, 60) if p["tipo"] == "mergulho" else (60, 60, 80))
    asa = 0 if morto else int(math.sin(t * 0.3 + p["ang"]) * 9)
    pygame.draw.ellipse(tela, cor, (x - 15, y - 8, 30, 16))
    pygame.draw.circle(tela, cor, (x + 13 * d, y - 4), 7)
    pygame.draw.polygon(tela, (245, 180, 50),
                        [(x + 19 * d, y - 4), (x + 27 * d, y - 2), (x + 19 * d, y)])
    pygame.draw.polygon(tela, (90, 90, 120), [(x - 4, y - 4), (x + 6, y - 4), (x, y - 12 - asa)])
    pygame.draw.circle(tela, (255, 255, 255), (x + 15 * d, y - 6), 2)
    pygame.draw.polygon(tela, cor, [(x - 14 * d, y), (x - 24 * d, y - 4), (x - 24 * d, y + 4)])
    if p["estado"] == "aviso":                      # "!" avisando o mergulho
        pygame.draw.rect(tela, (255, 60, 60), (x - 2, y - 36, 5, 13))
        pygame.draw.circle(tela, (255, 60, 60), (x, y - 17), 3)


def desenhar_bola(tela, b, cam, t):
    x, y = int(b["x"] - cam), int(b["y"])
    pygame.draw.circle(tela, (255, 110, 30), (x, y), 8)
    pygame.draw.circle(tela, (255, 220, 70), (x, y), 4)
    pygame.draw.circle(tela, (255, 150, 50), (x - int(b["vx"] * 1.5), y), 5)


# ----------------------------------------------------------------------------
# JOGO
# ----------------------------------------------------------------------------
class Jogo:
    def __init__(self):
        pygame.init()
        self.audio = True
        try:
            pygame.mixer.init()
        except pygame.error:
            self.audio = False
        self.tela = pygame.display.set_mode((LARGURA, ALTURA))
        pygame.display.set_caption("Romeu: Rumo a Casa")
        self.relogio = pygame.time.Clock()
        self.f_titulo = pygame.font.SysFont("arial", 50, bold=True)
        self.f_grande = pygame.font.SysFont("arial", 30, bold=True)
        self.f_media = pygame.font.SysFont("arial", 22)
        self.f_peq = pygame.font.SysFont("arial", 18)
        self.imagem = self.carregar_imagem()
        self.sons = {n: self.carregar_som(n) for n in
                     ("pulo", "treat", "dano", "queda", "vitoria", "fogo", "pisao")}
        self.estado = "MENU"
        self.t = 0
        self.iniciar_musica()

    # ---- assets opcionais ---------------------------------------------------
    def carregar_imagem(self):
        arq = caminho("imagens", "romeu.png")
        if os.path.exists(arq):
            img = pygame.image.load(arq).convert_alpha()
            return pygame.transform.smoothscale(img, (70, 64))
        return None

    def carregar_som(self, nome):
        if not self.audio:
            return None
        for ext in (".wav", ".ogg", ".mp3"):
            arq = caminho("sons", nome + ext)
            if os.path.exists(arq):
                return pygame.mixer.Sound(arq)
        return None

    def iniciar_musica(self):
        if not self.audio:
            return
        arq = caminho("sons", "musica.mp3")
        if os.path.exists(arq):
            pygame.mixer.music.load(arq)
            pygame.mixer.music.set_volume(0.3)
            pygame.mixer.music.play(-1)

    def tocar(self, nome):
        if self.sons.get(nome):
            self.sons[nome].play()

    # ---- estados --------------------------------------------------------------
    def novo_jogo(self):
        """Comeca (ou recomeca) tudo do inicio."""
        self.mundo = gerar_mundo()
        self.x, self.y = 120.0, 440.0       # y = pes do Romeu
        self.vx = self.vy = 0.0
        self.dir = 1
        self.vidas = VIDAS_INICIAIS
        self.treats = 0
        self.invul = 0
        self.buffer = 0
        self.coyote = 6
        self.comer_timer = 0
        self.no_chao = True
        self.fogo = False            # poder de fogo
        self.bolas = []
        self.recarga = 0
        self.fogo_anim = 0
        self.derrotados = 0
        self.cam = -200.0
        self.bairro_atual = -1
        self.banner_timer = 0
        self.banner_txt = ""
        self.msg = ""
        self.msg_timer = 0
        self.entra_timer = 0
        self.estado = "JOGANDO"

    def reiniciar_bairro(self):
        """Depois de cair: volta para o comeco do bairro (fase) onde estava.
        Treats pegos neste bairro voltam ao mapa; os dos bairros anteriores ficam."""
        idx = self.idx_queda
        antigo = self.mundo
        self.mundo = gerar_mundo()
        self.treats = 0
        for o, n in zip(antigo["treats"], self.mundo["treats"]):
            if n["bairro"] < idx:
                n["viva"] = o["viva"]
                if not o["viva"]:
                    self.treats += 1
        # primeiro predio do bairro
        if idx == 0:
            alvo = self.mundo["predios"][0]["rect"]
            self.x = 120.0
        else:
            alvo = next(d["rect"] for d in self.mundo["predios"]
                        if d["rect"].left >= idx * TAM_BAIRRO)
            self.x = alvo.left + 70.0
        self.y = float(alvo.top)
        self.vx = self.vy = 0.0
        self.dir = 1
        self.fogo = False
        self.bolas = []
        self.invul = INVUL_FRAMES
        self.buffer = 0
        self.coyote = 6
        self.no_chao = True
        self.cam = self.x - LARGURA * 0.40
        self.bairro_atual = -1
        self.msg_timer = 0
        self.estado = "JOGANDO"

    def fim_ruim(self, motivo, caiu):
        self.motivo = motivo
        self.caiu = caiu
        self.fim_timer = 220
        self.estado = "FIM_RUIM"
        self.tocar("queda" if caiu else "dano")

    def levar_dano(self, bx):
        self.invul = INVUL_FRAMES
        self.vy = -6.0
        self.vx = -5.0 if self.x < bx else 5.0
        self.tocar("dano")
        if self.fogo:                      # como no Mario: perde o poder primeiro
            self.fogo = False
            self.msg = "Romeu perdeu o fogo! Pegue outro treat dourado."
            self.msg_timer = 120
            return
        self.vidas -= 1
        if self.vidas <= 0:
            self.fim_ruim("Os pássaros venceram desta vez...", False)

    def atirar(self):
        """Romeu solta uma bola de fogo pela boca (so com o poder de fogo)."""
        if not self.fogo or self.recarga > 0 or len(self.bolas) >= FOGO_MAX_BOLAS:
            return
        self.recarga = FOGO_RECARGA
        self.fogo_anim = 10
        self.bolas.append(dict(x=self.x + self.dir * 30, y=self.y - 34,
                               vx=self.dir * 7.5, vy=-1.0, vida=120))
        self.tocar("fogo")

    def atualizar_bolas(self):
        m = self.mundo
        vivas = []
        for b in self.bolas:
            b["vida"] -= 1
            b["x"] += b["vx"]
            rb = pygame.Rect(int(b["x"]) - 6, int(b["y"]) - 6, 12, 12)
            morreu = b["vida"] <= 0
            for bl in m["blocos"]:
                if not bl["oneway"] and rb.colliderect(bl["rect"]):
                    morreu = True                 # bateu na parede
                    break
            if morreu:
                continue
            b["vy"] += 0.45                       # quica nos telhados
            b["y"] += b["vy"]
            rb = pygame.Rect(int(b["x"]) - 6, int(b["y"]) - 6, 12, 12)
            for bl in m["blocos"]:
                if b["vy"] > 0 and rb.colliderect(bl["rect"]):
                    b["y"] = bl["rect"].top - 6
                    b["vy"] = -5.0
                    break
            if b["y"] > ALTURA + 50:
                continue
            acertou = False
            for p in m["passaros"]:
                if p["estado"] != "morto" and rb.colliderect(rect_passaro(p)):
                    p["estado"] = "morto"
                    p["timer"] = 45
                    self.derrotados += 1
                    acertou = True
                    break
            if not acertou:
                vivas.append(b)
        self.bolas = vivas

    # ---- eventos --------------------------------------------------------------
    def eventos(self):
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if e.type != pygame.KEYDOWN:
                continue
            if e.key == pygame.K_ESCAPE:
                if self.estado == "MENU":
                    pygame.quit()
                    sys.exit()
                self.estado = "MENU"
            elif e.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                if self.estado in ("MENU", "FIM_RUIM", "VITORIA"):
                    self.novo_jogo()
                elif self.estado == "QUEDA":
                    self.reiniciar_bairro()
            elif e.key in (pygame.K_SPACE, pygame.K_UP, pygame.K_w):
                if self.estado == "JOGANDO":
                    self.buffer = 8      # memoriza o toque por alguns frames
            elif e.key in (pygame.K_f, pygame.K_z):
                if self.estado == "JOGANDO":
                    self.atirar()

    # ---- logica ---------------------------------------------------------------
    def rect_jogador(self):
        return pygame.Rect(int(round(self.x - JOGADOR_L / 2)),
                           int(round(self.y - JOGADOR_A)), JOGADOR_L, JOGADOR_A)

    def aterrissar(self, topo):
        self.y = float(topo)
        self.vy = 0.0
        self.coyote = 6
        self.no_chao = True

    def atualizar(self):
        self.t += 1
        if self.estado == "JOGANDO":
            self.atualizar_jogo()
        elif self.estado == "ENTRANDO":
            self.atualizar_entrada()
        elif self.estado == "QUEDA":
            self.fim_timer -= 1
            if self.fim_timer <= 0:
                self.reiniciar_bairro()
        elif self.estado == "FIM_RUIM":
            self.fim_timer -= 1
            if self.fim_timer <= 0:
                self.novo_jogo()

    def atualizar_entrada(self):
        """Romeu anda ate a porta e entra em casa."""
        self.entra_timer += 1
        alvo = self.mundo["porta"].centerx
        self.x += max(-2.0, min(2.0, alvo - self.x))
        self.dir = 1 if alvo >= self.x else -1
        if self.entra_timer > 100:
            self.estado = "VITORIA"
            self.tocar("vitoria")

    def atualizar_jogo(self):
        m = self.mundo
        teclas = pygame.key.get_pressed()
        esq = teclas[pygame.K_LEFT] or teclas[pygame.K_a]
        dire = teclas[pygame.K_RIGHT] or teclas[pygame.K_d]
        dir_ = int(bool(dire)) - int(bool(esq))
        segurando = teclas[pygame.K_SPACE] or teclas[pygame.K_UP] or teclas[pygame.K_w]

        for nome in ("buffer", "coyote", "invul", "comer_timer", "msg_timer", "banner_timer", "recarga", "fogo_anim"):
            setattr(self, nome, max(0, getattr(self, nome) - 1))

        # --- movimento horizontal (aceleracao + atrito)
        if dir_:
            self.vx = max(-VEL_MAX, min(VEL_MAX, self.vx + ACEL * dir_))
            self.dir = dir_
        elif abs(self.vx) <= ATRITO:
            self.vx = 0.0
        else:
            self.vx -= ATRITO if self.vx > 0 else -ATRITO

        # --- pulo
        if self.buffer > 0 and self.coyote > 0:
            self.vy = FORCA_PULO
            self.buffer = self.coyote = 0
            self.tocar("pulo")

        # --- colisao horizontal
        self.x = max(self.x + self.vx, -350.0)
        r = self.rect_jogador()
        for b in m["blocos"]:
            if b["oneway"]:
                continue
            br = b["rect"]
            if r.colliderect(br):
                if self.vx > 0:
                    self.x = br.left - JOGADOR_L / 2
                elif self.vx < 0:
                    self.x = br.right + JOGADOR_L / 2
                self.vx = 0.0
                r = self.rect_jogador()

        # --- gravidade + colisao vertical
        y_ant = self.y
        g = G_SEGURANDO if (segurando and self.vy < 0) else G_NORMAL
        self.vy = min(self.vy + g, 16.0)
        self.y += self.vy
        self.no_chao = False
        r = self.rect_jogador()
        for b in m["blocos"]:
            br = b["rect"]
            if not r.colliderect(br):
                continue
            if b["oneway"]:                      # sacada: so pousa vindo de cima
                if self.vy >= 0 and y_ant <= br.top + 1:
                    self.aterrissar(br.top)
            elif self.vy >= 0:
                self.aterrissar(br.top)
            else:                                # bateu a cabeca
                self.y = float(br.bottom + JOGADOR_A)
                self.vy = 0.0
            r = self.rect_jogador()

        # --- caiu do predio
        if self.y > ALTURA + 100:
            self.vidas -= 1
            if self.vidas <= 0:
                return self.fim_ruim("Romeu caiu do prédio e ficou sem vidas!", True)
            self.idx_queda = paleta(self.x)["idx"]
            self.caiu = True
            self.fim_timer = 110
            self.estado = "QUEDA"
            self.tocar("queda")
            return

        hb = self.rect_jogador()

        # --- passaros (movimento + colisao)
        for p in m["passaros"]:
            atualizar_passaro(p, self.x, self.y)
            if p["estado"] == "morto":
                continue
            pr = rect_passaro(p)
            if hb.colliderect(pr) and self.vy > 0 and y_ant <= pr.top + 8:
                p["estado"] = "morto"              # pulou em cima: derruba o passaro
                p["timer"] = 45
                self.derrotados += 1
                self.vy = -10.5 if segurando else -8.0
                self.coyote = 0
                self.tocar("pisao")
            elif self.invul == 0 and hb.inflate(-8, -6).colliderect(pr):
                self.levar_dano(p["cx"])
                if self.estado != "JOGANDO":
                    return
        m["passaros"] = [p for p in m["passaros"]
                         if not (p["estado"] == "morto" and p["timer"] <= 0)]

        # --- bolas de fogo
        self.atualizar_bolas()

        # --- treats
        area = hb.inflate(10, 10)
        for tr in m["treats"]:
            if tr["viva"] and area.colliderect(pygame.Rect(int(tr["x"]) - 12, int(tr["y"]) - 12, 24, 24)):
                tr["viva"] = False
                self.treats += 1
                self.comer_timer = 15
                self.tocar("treat")
                if tr.get("tipo") == "fogo":
                    self.fogo = True
                    self.msg = "FOGO! Aperte F ou Z para soltar fogo pela boca."
                    self.msg_timer = 150

        # --- porta
        if hb.colliderect(m["porta"]):
            if self.treats >= TREATS_NECESSARIOS:
                self.estado = "ENTRANDO"
                self.entra_timer = 0
                return
            self.msg = f"Porta trancada! Faltam {TREATS_NECESSARIOS - self.treats} treats."
            self.msg_timer = 120

        # --- bairro atual (banner)
        idx = paleta(self.x)["idx"]
        if idx != self.bairro_atual:
            self.bairro_atual = idx
            self.banner_txt = f"BAIRRO {idx + 1}: {BAIRROS[idx]['nome']}"
            self.banner_timer = 150

        # --- camera
        alvo = self.x - LARGURA * 0.40
        self.cam = max(-300.0, self.cam + (alvo - self.cam) * 0.12)

    # ---- desenho --------------------------------------------------------------
    def desenhar(self):
        if self.estado == "MENU":
            self.desenhar_menu()
        elif self.estado == "VITORIA":
            self.tela_vitoria()
        else:
            self.desenhar_cena()
            if self.estado in ("FIM_RUIM", "QUEDA"):
                self.tela_fim_ruim()
        pygame.display.flip()

    def desenhar_cena(self):
        m = self.mundo
        cam = int(self.cam)
        pal = paleta(self.x)
        desenhar_fundo(self.tela, m, cam, pal)
        for d in m["predios"]:
            desenhar_predio(self.tela, d, cam, pal["predio"], pal["noite"])
        aberta = self.estado in ("ENTRANDO", "VITORIA")
        desenhar_final(self.tela, m, cam, aberta, self.t)
        for tr in m["treats"]:
            if tr["viva"]:
                desenhar_treat(self.tela, tr, cam, self.t)
        for p in m["passaros"]:
            desenhar_passaro(self.tela, p, cam, self.t)
        for b in self.bolas:
            desenhar_bola(self.tela, b, cam, self.t)
        entrou = self.estado == "ENTRANDO" and self.entra_timer > 70
        piscando = self.invul > 0 and (self.invul // 5) % 2
        if self.estado not in ("FIM_RUIM", "QUEDA") and not entrou and not piscando:
            andando = abs(self.vx) > 0.5
            s, ax, ay = romeu_surf(self.t, not self.no_chao, andando,
                                   self.comer_timer, self.imagem, self.dir < 0)
            self.tela.blit(s, (int(self.x) - cam - ax, int(self.y) - ay))
            if self.fogo_anim > 0:       # chama saindo da boca
                fx = int(self.x) - cam + self.dir * 34
                fy = int(self.y) - 34
                r = 4 + (10 - self.fogo_anim)
                pygame.draw.circle(self.tela, (255, 110, 30), (fx + self.dir * r, fy), r + 2)
                pygame.draw.circle(self.tela, (255, 220, 70), (fx + self.dir * r // 2, fy), max(2, r - 2))
        self.desenhar_hud(pal)

    def desenhar_hud(self, pal):
        # treats
        desenhar_treat(self.tela, dict(x=28, y=26), 0, 0)
        cor = (130, 240, 130) if self.treats >= TREATS_NECESSARIOS else (255, 255, 255)
        texto(self.tela, f"{self.treats}/{TREATS_NECESSARIOS}", self.f_grande, cor, (50, 8))
        if self.fogo:
            pygame.draw.polygon(self.tela, (255, 110, 30), [(15, 96), (23, 74), (31, 96)])
            pygame.draw.polygon(self.tela, (255, 220, 70), [(19, 96), (23, 84), (27, 96)])
            texto(self.tela, "FOGO (F / Z)", self.f_peq, (255, 200, 90), (38, 76))
        # vidas
        for i in range(self.vidas):
            coracao(self.tela, 24 + i * 30, 62, 10, (235, 60, 90))
        # progresso ate a casa
        meta = self.mundo["fx"] + 830
        prog = max(0.0, min(1.0, self.x / meta))
        pygame.draw.rect(self.tela, (30, 30, 30), (LARGURA - 215, 14, 200, 10), border_radius=4)
        pygame.draw.rect(self.tela, (255, 255, 255), (LARGURA - 215, 14, int(200 * prog), 10), border_radius=4)
        texto(self.tela, "CASA", self.f_peq, (255, 255, 255), (LARGURA - 215, 28))
        if self.banner_timer > 0:
            texto(self.tela, self.banner_txt, self.f_grande, (255, 255, 255),
                  (LARGURA // 2, 120), centro=True)
        if self.msg_timer > 0:
            texto(self.tela, self.msg, self.f_media, (255, 230, 120),
                  (LARGURA // 2, 180), centro=True)
        if self.treats >= TREATS_NECESSARIOS and self.msg_timer == 0 and self.banner_timer == 0:
            texto(self.tela, f"{TREATS_NECESSARIOS} treats! Va para a sacada e entre em casa!", self.f_media,
                  (130, 240, 130), (LARGURA // 2, 90), centro=True)

    def tela_fim_ruim(self):
        veu = pygame.Surface((LARGURA, ALTURA), pygame.SRCALPHA)
        veu.fill((0, 0, 0, 170))
        self.tela.blit(veu, (0, 0))
        if self.caiu:   # Romeu girando e caindo
            s, ax, ay = romeu_surf(self.t, True, False, 0, self.imagem, False)
            rot = pygame.transform.rotate(s, (self.t * 9) % 360)
            cy = (self.t * 7) % (ALTURA + 100) - 50
            self.tela.blit(rot, rot.get_rect(center=(LARGURA // 2, int(cy))))
        if self.estado == "QUEDA":
            nome = BAIRROS[self.idx_queda]["nome"]
            texto(self.tela, "OPS!", self.f_titulo, (255, 200, 110), (LARGURA // 2, 220), centro=True)
            texto(self.tela, "Romeu caiu do prédio!", self.f_grande, (255, 255, 255), (LARGURA // 2, 290), centro=True)
            texto(self.tela, f"Voltando ao início do bairro {self.idx_queda + 1}: {nome}",
                  self.f_media, (255, 255, 255), (LARGURA // 2, 335), centro=True)
            texto(self.tela, f"Vidas restantes: {self.vidas}", self.f_media, (255, 150, 170),
                  (LARGURA // 2, 370), centro=True)
            texto(self.tela, "ENTER – continuar", self.f_peq, (255, 255, 255), (LARGURA // 2, 410), centro=True)
        else:
            texto(self.tela, "FIM DE JOGO", self.f_titulo, (255, 110, 110), (LARGURA // 2, 230), centro=True)
            texto(self.tela, self.motivo, self.f_grande, (255, 255, 255), (LARGURA // 2, 300), centro=True)
            texto(self.tela, "O jogo recomeça do início...", self.f_media, (255, 255, 255),
                  (LARGURA // 2, 350), centro=True)
            texto(self.tela, "ENTER – recomeçar agora   |   ESC – menu", self.f_peq,
                  (255, 255, 255), (LARGURA // 2, 400), centro=True)

    def tela_vitoria(self):
        t = self.t
        self.tela.fill((255, 214, 170))                      # parede quente
        pygame.draw.rect(self.tela, (160, 110, 70), (0, 430, LARGURA, ALTURA - 430))
        pygame.draw.rect(self.tela, (120, 170, 230), (80, 90, 150, 140))   # janela
        pygame.draw.line(self.tela, (255, 255, 255), (155, 90), (155, 230), 4)
        pygame.draw.line(self.tela, (255, 255, 255), (80, 160), (230, 160), 4)
        pygame.draw.ellipse(self.tela, (200, 90, 90), (260, 400, 280, 70))   # caminha
        pygame.draw.ellipse(self.tela, (230, 130, 130), (280, 410, 240, 50))
        s, ax, ay = romeu_surf(t, False, False, 20, self.imagem, False)
        self.tela.blit(s, (400 - ax, 440 - ay))
        pygame.draw.ellipse(self.tela, (90, 130, 200), (590, 440, 110, 34))   # tigela
        for i in range(5):
            desenhar_treat(self.tela, dict(x=620 + i * 14, y=436), 0, t + i * 7)
        for i in range(4):
            cy = 330 - ((t * 1.2 + i * 40) % 170)
            coracao(self.tela, 370 + i * 24, int(cy), 12, (240, 70, 110))
        texto(self.tela, "ROMEU ENTROU EM CASA!", self.f_titulo, (255, 255, 255), (LARGURA // 2, 50), centro=True)
        texto(self.tela, f"Dog treats coletados: {self.treats}/{len(self.mundo['treats'])}",
              self.f_grande, (255, 255, 255), (LARGURA // 2, 110), centro=True)
        texto(self.tela, f"Pássaros derrubados: {self.derrotados}", self.f_media,
              (255, 255, 255), (LARGURA // 2, 150), centro=True)
        texto(self.tela, "Fim da demo – lar, doce lar!", self.f_media, (255, 255, 255),
              (LARGURA // 2, 520), centro=True)
        texto(self.tela, "ENTER – jogar de novo   |   ESC – menu", self.f_peq,
              (255, 255, 255), (LARGURA // 2, 565), centro=True)

    def desenhar_menu(self):
        self.tela.fill((120, 190, 255))
        for i in range(8):
            h = 120 + (i * 53) % 140
            pygame.draw.rect(self.tela, (95, 105, 140), (i * 110 - 10, ALTURA - h, 90, h))
        pygame.draw.rect(self.tela, (70, 80, 110), (0, ALTURA - 60, LARGURA, 60))
        texto(self.tela, "ROMEU: RUMO A CASA", self.f_titulo, (255, 255, 255), (LARGURA // 2, 55), centro=True)
        texto(self.tela, f"Colete {TREATS_NECESSARIOS} dog treats, desvie (ou queime) os pássaros e entre em casa!",
              self.f_peq, (255, 255, 255), (LARGURA // 2, 100), centro=True)
        caixa = pygame.Rect(LARGURA // 2 - 310, 125, 620, 255)
        veu = pygame.Surface(caixa.size, pygame.SRCALPHA)
        veu.fill((0, 0, 0, 150))
        self.tela.blit(veu, caixa.topleft)
        texto(self.tela, "CONTROLES", self.f_grande, (255, 230, 120), (LARGURA // 2, 148), centro=True)
        linhas = ["SETAS ou A / D  –  Andar",
                  "ESPAÇO, SETA CIMA ou W  –  Pular (segure = pulo mais alto)",
                  "F ou Z  –  Soltar fogo (pegue o treat dourado)",
                  "Pule em cima dos pássaros para derrubá-los!",
                  "ENTER  –  Jogar",
                  "ESC  –  Sair / voltar ao menu"]
        for i, l in enumerate(linhas):
            texto(self.tela, l, self.f_media, (255, 255, 255), (LARGURA // 2, 188 + i * 28), centro=True)
        texto(self.tela, "Cair do prédio = volta ao início do bairro. Sem vidas = recomeça tudo!",
              self.f_peq, (255, 170, 170), (LARGURA // 2, 396), centro=True)
        pulo = abs(math.sin(self.t * 0.07)) * 40
        s, ax, ay = romeu_surf(self.t, pulo > 5, False, 0, self.imagem, False)
        self.tela.blit(s, (LARGURA // 2 - ax, int(ALTURA - 60 - pulo) - ay))
        if (self.t // 30) % 2 == 0:
            texto(self.tela, "Pressione ENTER para começar", self.f_grande,
                  (255, 255, 255), (LARGURA // 2, 432), centro=True)


def main():
    jogo = Jogo()
    while True:
        jogo.eventos()
        jogo.atualizar()
        jogo.desenhar()
        jogo.relogio.tick(FPS)


if __name__ == "__main__":
    main()
