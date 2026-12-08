from math import hypot
from random import Random

import pygame


def _dibujar_pasto(lienzo, rng, escala):
    ancho, alto = lienzo.get_size()
    claro = pygame.Color("#E0EAD2")
    oscuro = pygame.Color("#B6CCA4")
    for y in range(alto):
        color = claro.lerp(oscuro, y / max(1, alto - 1))
        pygame.draw.line(lienzo, color, (0, y), (ancho, y))

    manchas = pygame.Surface((12, 8), pygame.SRCALPHA)
    for y in range(manchas.get_height()):
        for x in range(manchas.get_width()):
            color = rng.choice(((240, 239, 197), (166, 192, 142), (122, 160, 107)))
            manchas.set_at((x, y), (*color, rng.randint(12, 48)))
    lienzo.blit(pygame.transform.smoothscale(manchas, (ancho, alto)), (0, 0))

    for _ in range(int(ancho * alto / (480 * escala**2))):
        x, y = rng.randrange(ancho), rng.randrange(alto)
        altura = rng.randint(2, 5) * escala
        color = rng.choice(("#86A676", "#9AB68A", "#B1C79C", "#C3D4AF"))
        pygame.draw.line(lienzo, color, (x, y), (x - escala, y - altura), escala)
        if rng.random() < 0.38:
            pygame.draw.line(lienzo, color, (x, y), (x + 2 * escala, y - altura + escala), escala)

    for _ in range(32):
        punto = rng.randrange(ancho), rng.randrange(alto)
        pygame.draw.circle(lienzo, rng.choice(("#EBE9AF", "#D1D7A2", "#94AD79")), punto, escala)


def _dibujar_camino(lienzo, origen, destino, rng, escala):
    for ancho, color in ((22, "#839B78"), (17, "#A8865E"), (13, "#DCC091")):
        ancho *= escala
        pygame.draw.line(lienzo, color, origen, destino, ancho)
        pygame.draw.circle(lienzo, color, origen, ancho // 2)
        pygame.draw.circle(lienzo, color, destino, ancho // 2)

    dx, dy = destino[0] - origen[0], destino[1] - origen[1]
    largo = hypot(dx, dy)
    if largo == 0:
        return
    for _ in range(int(largo / (4 * escala))):
        avance = rng.random()
        lado = rng.uniform(-4, 4) * escala
        x = round(origen[0] + dx * avance - dy / largo * lado)
        y = round(origen[1] + dy * avance + dx / largo * lado)
        color = rng.choice(("#BD9D70", "#C8A97B", "#E8CB99"))
        pygame.draw.circle(lienzo, color, (x, y), escala)


def _cubrir_con_textura(lienzo, textura, ancho):
    alto = max(1, round(textura.get_height() * ancho / textura.get_width()))
    baldosa = pygame.transform.smoothscale(textura, (ancho, alto))
    for y in range(0, lienzo.get_height(), alto):
        for x in range(0, lienzo.get_width(), ancho):
            lienzo.blit(baldosa, (x, y))


def crear_paisaje(grafo, centros, area, textura):
    """Dibuja el terreno y los caminos estáticos de una red."""
    escala = 2
    rng = Random(7)
    lienzo = pygame.Surface((area.width * escala, area.height * escala))
    elevada = grafo.red == "GE"
    if textura is not None:
        lienzo.fill("#B6CCA4" if elevada else "#A99A8C")
        _cubrir_con_textura(lienzo, textura, (420 if elevada else 320) * escala)
    elif elevada:
        _dibujar_pasto(lienzo, rng, escala)
    else:
        lienzo.fill("#E7DFD4")
    relativos = {
        vertice: ((x - area.x) * escala, (y - area.y) * escala)
        for vertice, (x, y) in centros.items()
    }
    for conexion in grafo.conexiones.values():
        origen = relativos[conexion["origen"]]
        destino = relativos[conexion["destino"]]
        if not elevada:
            for ancho, color in ((15, "#544C45"), (11, "#CCBBA6")):
                ancho *= escala
                pygame.draw.line(lienzo, color, origen, destino, ancho)
                pygame.draw.circle(lienzo, color, origen, ancho // 2)
                pygame.draw.circle(lienzo, color, destino, ancho // 2)
        elif conexion["tipo"] == "camino":
            _dibujar_camino(lienzo, origen, destino, rng, escala)

    fondo = pygame.transform.smoothscale(lienzo, area.size).convert_alpha()
    mascara = pygame.Surface(area.size, pygame.SRCALPHA)
    pygame.draw.rect(mascara, "white", mascara.get_rect(), border_radius=12)
    fondo.blit(mascara, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
    return fondo
