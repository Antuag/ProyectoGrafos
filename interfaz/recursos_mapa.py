from math import atan2, degrees, hypot
from pathlib import Path

import pygame


CARPETA_ASSETS = Path(__file__).resolve().parent.parent / "assets"
GROSOR_PUENTE = 20


def cargar_png(nombre):
    ruta = CARPETA_ASSETS / f"{nombre}.png"
    if not ruta.is_file():
        return None
    try:
        imagen = pygame.image.load(str(ruta)).convert_alpha()
    except (OSError, pygame.error):
        return None
    marco = imagen.get_bounding_rect(min_alpha=16)
    return imagen.subsurface(marco).copy() if marco.width and marco.height else None


class RecursosMapa:
    def __init__(self):
        tamanos = {
            "soldado": 30,
            "infanteria": 32,
            "francotirador": 34,
            "artillero": 34,
            "moto": 42,
            "convoy": 36,
            "tanque": 34,
            "camion": 34,
            "robot": 29,
            "helicoptero": 44,
            "base": 42,
            "torre": 42,
            "candidato": 27,
            "entrada": 32,
            "salida": 30,
        }
        self.sprites = {}
        for nombre, tamano in tamanos.items():
            imagen = cargar_png(nombre)
            if imagen is not None:
                ancho, alto = imagen.get_size()
                escala = tamano / max(ancho, alto)
                medida = (max(1, round(ancho * escala)), max(1, round(alto * escala)))
                reducir = pygame.transform.smoothscale if escala < 0.5 else pygame.transform.scale
                self.sprites[nombre] = reducir(imagen, medida)
        self.pasto = cargar_png("pasto")
        self.suelo = cargar_png("suelo")
        self.tabla = cargar_png("puente")
        self.tabla_rota = cargar_png("puente_roto")
        self.puentes = {}
        self.rotaciones = {}

    def dibujar_sprite(self, pantalla, nombre, centro, direccion=None):
        imagen = self.sprites.get(nombre)
        if imagen is None:
            return False
        if direccion and direccion != (0, 0):
            dx, dy = direccion
            angulo = round(-degrees(atan2(dy, dx)))
            clave = (nombre, angulo)
            if clave not in self.rotaciones:
                self.rotaciones[clave] = pygame.transform.rotate(imagen, angulo)
            imagen = self.rotaciones[clave]
        pantalla.blit(imagen, imagen.get_rect(center=centro))
        return True

    def imagen_puente(self, origen, destino, habilitado):
        if self.tabla is None or (not habilitado and self.tabla_rota is None):
            return None
        dx = destino[0] - origen[0]
        dy = destino[1] - origen[1]
        clave = (dx, dy, habilitado)
        if clave in self.puentes:
            return self.puentes[clave]

        largo = max(1, round(hypot(dx, dy)))
        ancho_tabla = GROSOR_PUENTE * self.tabla.get_width() / self.tabla.get_height()
        cantidad = max(1, round(largo / ancho_tabla))
        pasarela = pygame.Surface((largo, GROSOR_PUENTE), pygame.SRCALPHA)
        for i in range(cantidad):
            inicio = i * largo // cantidad
            fin = (i + 1) * largo // cantidad
            pieza = self.tabla_rota if not habilitado and i == cantidad // 2 else self.tabla
            pasarela.blit(pygame.transform.scale(pieza, (fin - inicio, GROSOR_PUENTE)), (inicio, 0))

        imagen = pygame.transform.rotate(pasarela, -degrees(atan2(dy, dx)))
        self.puentes[clave] = imagen
        return imagen
