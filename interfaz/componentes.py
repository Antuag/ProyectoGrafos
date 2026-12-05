import pygame


TAMANO_INICIAL = (1280, 720)
TAMANO_MINIMO = (1024, 720)


class DistribucionVisor:
    """Compute the map, controls and footer in one coordinate system."""

    def __init__(self, tamano):
        ancho, alto = tamano
        margen, separacion = 24, 16
        ancho_panel = min(420, max(340, round(ancho * 0.31)))
        self.area = pygame.Rect(
            margen, 116, ancho - margen * 2 - separacion - ancho_panel, alto - 184
        )
        self.panel = pygame.Rect(self.area.right + separacion, self.area.y, ancho_panel, self.area.height)
        self.pie = pygame.Rect(margen, self.area.bottom + 10, ancho - margen * 2, 56)
        self.barra = []
        ancho_barra = ancho - margen * 2 - 5 * 8
        for i in range(6):
            x = margen + i * 8 + i * ancho_barra // 6
            ancho_boton = (i + 1) * ancho_barra // 6 - i * ancho_barra // 6
            self.barra.append(pygame.Rect(x, 64, ancho_boton, 38))
        self.abrir, self.tab_ge, self.tab_gm, self.abrir_otro, _, self.iniciar = self.barra
        self.pausar = self.volver = self.abrir
        self.salir = self.tab_ge
        self.pestanas_panel = dict(zip(("principal", "ruta", "registro"), self.barra[3:]))
        self.cuadro = pygame.Rect(0, 0, 370, 210)
        self.cuadro.center = self.area.center
        x, y = self.cuadro.topleft
        self.continuar = pygame.Rect(x + 25, y + 155, 140, 39)
        self.volver_partida = pygame.Rect(x + 190, y + 155, 155, 39)
        self.filtro = pygame.Rect(self.panel.x + 16, self.panel.y + 65, 235, 32)
        self.lineas_previa = (self.panel.height - 30) // 24
        self.lineas_panel = (self.panel.height - 158) // 22


def lienzo_para(ventana):
    ancho, alto = ventana.get_size()
    minimo_ancho, minimo_alto = TAMANO_MINIMO
    return pygame.Surface((max(ancho, minimo_ancho), max(alto, minimo_alto))).convert()


def posicion_en_lienzo(pos, ventana, lienzo):
    zona = _zona_visible(ventana, lienzo)
    return (
        round((pos[0] - zona.x) * lienzo.get_width() / zona.width),
        round((pos[1] - zona.y) * lienzo.get_height() / zona.height),
    )


def _zona_visible(ventana, lienzo):
    escala = min(
        ventana.get_width() / lienzo.get_width(), ventana.get_height() / lienzo.get_height(),
    )
    zona = pygame.Rect(
        0, 0, max(1, round(lienzo.get_width() * escala)),
        max(1, round(lienzo.get_height() * escala)),
    )
    zona.center = ventana.get_rect().center
    return zona


def presentar(ventana, lienzo):
    if ventana.get_size() == lienzo.get_size():
        ventana.blit(lienzo, (0, 0))
    else:
        zona = _zona_visible(ventana, lienzo)
        ventana.fill("#203D35")
        imagen = pygame.transform.smoothscale(lienzo, zona.size)
        ventana.blit(imagen, zona)
    pygame.display.flip()


def texto(pantalla, fuente, frase, punto, color="#24453D"):
    pantalla.blit(fuente.render(frase, True, color), punto)


def boton(pantalla, fuente, zona, nombre, activo, habilitado=True):
    fondo, tinta = ("#286950", "white") if activo else ("#E4EEE5", "#284538")
    if not habilitado:
        fondo, tinta = "#EEEEEC", "#626D67"
    pygame.draw.rect(pantalla, fondo, zona, border_radius=8)
    if not activo:
        pygame.draw.rect(pantalla, "#B4C8B8", zona, width=1, border_radius=8)
    imagen = fuente.render(nombre, True, tinta)
    pantalla.blit(imagen, imagen.get_rect(center=zona.center))


def casilla(pantalla, fuente, zona, nombre, marcada):
    fondo, tinta = ("#286950", "white") if marcada else ("#F3F6F1", "#284538")
    pygame.draw.rect(pantalla, fondo, zona, border_radius=5)
    cuadro = pygame.Rect(zona.x + 6, zona.centery - 7, 14, 14)
    pygame.draw.rect(pantalla, tinta, cuadro, width=1, border_radius=3)
    if marcada:
        x, y = cuadro.topleft
        pygame.draw.lines(pantalla, tinta, False, [(x + 3, y + 7), (x + 6, y + 10), (x + 11, y + 4)], 2)
    imagen = fuente.render(nombre, True, tinta)
    pantalla.blit(imagen, imagen.get_rect(midleft=(cuadro.right + 5, zona.centery)))


def ajustar_lineas(frase, fuente, ancho):
    palabras = frase.split()
    if not palabras:
        return [""]
    lineas = []
    linea = palabras[0]
    for palabra in palabras[1:]:
        candidata = f"{linea} {palabra}"
        if fuente.size(candidata)[0] <= ancho:
            linea = candidata
        else:
            lineas.append(linea)
            linea = palabra
    lineas.append(linea)
    return lineas


def vertice_en_clic(posicion, centros):
    clic_x, clic_y = posicion
    for id_n, (x, y) in centros.items():
        if (clic_x - x) ** 2 + (clic_y - y) ** 2 <= 20**2:
            return id_n
    return None
