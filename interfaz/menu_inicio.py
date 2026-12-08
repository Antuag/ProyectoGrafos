from pathlib import Path

import pygame

from interfaz import TITULO_JUEGO
from interfaz.componentes import ajustar_lineas, texto
from interfaz.recursos_mapa import cargar_png


CARPETA_ESCENARIOS = Path(__file__).resolve().parent.parent / "escenarios"
MAPAS = {
    "mapas_prueba": ("Primer despliegue", "Compra y envía tu primer soldado."),
    "operaciones": ("Operaciones", "Puentes, motos y helicóptero."),
    "corredor_ampliado": ("Corredor ampliado", "Mapa grande con tres ramales."),
    "combate_y_desvio": ("Combate y desvío", "Cambia la ruta del convoy con la defensa."),
    "desempate_300": ("Desempate a los 300 s", "Ataque y llegada en el límite."),
    "resistencia_300": ("Resistencia", "Mantén la salida segura durante 300 s."),
}


class MenuInicio:
    def __init__(self):
        self.ilustracion = cargar_png("fondo_caldas")
        self.retrato = cargar_png("p-tardo")
        self.fondo = None
        self.general = None
        self.titulo = pygame.font.SysFont("segoeui", 51, bold=True)
        self.subtitulo = pygame.font.SysFont("segoeui", 24, bold=True)
        self.nombre_mapa = pygame.font.SysFont("segoeui", 17, bold=True)
        self.secundaria = pygame.font.SysFont("segoeui", 15)
        self.archivos = []
        self.scroll = 0
        self._proxima_revision = 0

    def ajustar(self, tamano):
        ancho, alto = tamano
        if self.ilustracion is not None:
            factor = max(ancho / self.ilustracion.get_width(), alto / self.ilustracion.get_height())
            medida = (round(self.ilustracion.get_width() * factor), round(self.ilustracion.get_height() * factor))
            self.fondo = pygame.transform.scale(self.ilustracion, medida)
        self.panel = pygame.Rect(40, 166, min(434, round(ancho * 0.40)), alto - 202)
        if self.retrato is not None:
            margen = max(24, round(ancho * 0.035))
            limite = pygame.Rect(
                self.panel.right + margen, 0,
                max(1, ancho - self.panel.right - 2 * margen),
                min(round(alto * 0.62), round(self.retrato.get_height() * 1.15)),
            )
            medida = self.retrato.get_rect().fit(limite).size
            self.general = pygame.transform.smoothscale(self.retrato, medida)
            self.zona_general = self.general.get_rect(bottomright=(ancho - margen, alto))
        self.abrir = pygame.Rect(self.panel.x + 18, self.panel.bottom - 52, 184, 34)
        self.salir = pygame.Rect(self.panel.right - 108, self.abrir.y, 90, 34)
        self.filas = [
            pygame.Rect(self.panel.x + 18, y, self.panel.width - 36, 45)
            for y in range(self.panel.y + 67, self.abrir.y - 66, 50)
        ]
        self.desplazar(0)

    def actualizar(self):
        ahora = pygame.time.get_ticks()
        if ahora < self._proxima_revision:
            return
        archivos = sorted(
            CARPETA_ESCENARIOS.glob("*.json"),
            key=lambda ruta: (list(MAPAS).index(ruta.stem) if ruta.stem in MAPAS else len(MAPAS), ruta.name.casefold()),
        )
        self.archivos = [ruta for ruta in archivos if ruta.is_file()]
        self._proxima_revision = ahora + 800
        self.desplazar(0)

    def desplazar(self, cantidad):
        maximo = max(0, len(self.archivos) - len(self.filas))
        self.scroll = max(0, min(self.scroll - cantidad, maximo))

    def escenario_en(self, posicion):
        for rect, ruta in zip(self.filas, self.archivos[self.scroll:]):
            if rect.collidepoint(posicion):
                return ruta
        return None

    def dibujar(self, pantalla, fuente, raton):
        pantalla.fill("#172F2B")
        if self.fondo is not None:
            pantalla.blit(self.fondo, (pantalla.get_width() - self.fondo.get_width(), 0))
        if self.general is not None:
            pantalla.blit(self.general, self.zona_general)
        tinta = "#FFF2D2"
        dorado = "#F0BD72"
        texto(pantalla, self.titulo, TITULO_JUEGO, (38, 39), tinta)
        for i, linea in enumerate(ajustar_lineas(
            "Detén el convoy antes de que llegue a la salida.", fuente, self.panel.width - 12,
        )):
            texto(pantalla, fuente, linea, (42, 111 + i * 20), "#F2DFC0")
        pygame.draw.rect(pantalla, "#1A322C", self.panel, border_radius=10)
        pygame.draw.rect(pantalla, "#67724E", self.panel, width=1, border_radius=10)
        x, y = self.panel.x + 18, self.panel.y
        texto(pantalla, self.subtitulo, "Escenarios disponibles", (x, y + 12), tinta)
        total = str(len(self.archivos))
        contador = self.nombre_mapa.render(total, True, dorado)
        pantalla.blit(contador, contador.get_rect(topright=(self.panel.right - 18, y + 19)))
        pygame.draw.line(pantalla, "#687050", (x, y + 54), (self.panel.right - 18, y + 54))
        for rect, ruta in zip(self.filas, self.archivos[self.scroll:]):
            titulo, detalle = MAPAS.get(ruta.stem, (ruta.stem.replace("_", " ").replace("-", " ").capitalize(), ruta.name))
            encima = rect.collidepoint(raton)
            pygame.draw.rect(pantalla, "#405744" if encima else "#29443A", rect, border_radius=5)
            pygame.draw.rect(pantalla, dorado if encima else "#486253", rect, width=1, border_radius=5)
            texto(pantalla, self.nombre_mapa, self._acortar(titulo, self.nombre_mapa, rect.width - 45),
                  (rect.x + 12, rect.y + 3), tinta)
            texto(pantalla, self.secundaria, self._acortar(detalle, self.secundaria, rect.width - 45),
                  (rect.x + 12, rect.y + 23), "#D0D5B8")
            texto(pantalla, self.subtitulo, "›", (rect.right - 23, rect.y + 4), dorado)
        if not self.archivos:
            texto(pantalla, fuente, "No hay escenarios en la carpeta.", (x, y + 72), tinta)
        if len(self.archivos) > len(self.filas):
            ultimo = min(len(self.archivos), self.scroll + len(self.filas))
            texto(pantalla, self.secundaria, f"Rueda del ratón · {self.scroll + 1}–{ultimo} de {len(self.archivos)}",
                  (x, self.abrir.y - 24), "#D0D5B8")
        self._dibujar_boton(pantalla, fuente, self.abrir, "Abrir otro JSON", "#E8B875", "#182D28", raton)
        self._dibujar_boton(pantalla, fuente, self.salir, "Salir", "#2B453A", tinta, raton)

    @staticmethod
    def _acortar(cadena, fuente, ancho):
        if fuente.size(cadena)[0] <= ancho:
            return cadena
        while cadena and fuente.size(cadena + "…")[0] > ancho:
            cadena = cadena[:-1]
        return cadena + "…"

    @staticmethod
    def _dibujar_boton(pantalla, fuente, rect, nombre, fondo, tinta, raton):
        pygame.draw.rect(pantalla, fondo, rect, border_radius=5)
        borde = "#FFE4B1" if rect.collidepoint(raton) else "#9B865C"
        pygame.draw.rect(pantalla, borde, rect, width=1, border_radius=5)
        imagen = fuente.render(nombre, True, tinta)
        pantalla.blit(imagen, imagen.get_rect(center=rect.center))
