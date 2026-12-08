import pygame

from interfaz.componentes import ajustar_lineas, boton, casilla, texto


class ReparacionesGE:
    """Selecciona un puente, un extremo y sus trabajadores para el motor."""

    def __init__(self, motor, panel):
        self.motor = motor
        self.transporte = motor.transporte
        self.puente = None
        self.origen = None
        self.seleccion = set()
        self.scroll = 0
        self.aviso = ""
        self.ajustar_panel(panel)

    def ajustar_panel(self, panel):
        self.panel = panel
        x, y, ancho = panel.x + 16, panel.y, panel.width - 32
        mitad = (ancho - 8) // 2
        self.volver = pygame.Rect(x + ancho - 140, y + 52, 140, 30)
        self.anterior = pygame.Rect(x, y + 148, mitad, 27)
        self.siguiente = pygame.Rect(x + mitad + 8, y + 148, mitad, 27)
        self.lados = (
            pygame.Rect(x, y + 212, mitad, 30),
            pygame.Rect(x + mitad + 8, y + 212, mitad, 30),
        )
        columna = (ancho - 12) // 3
        self.casillas = [
            pygame.Rect(x + i % 3 * (columna + 6), y + 280 + i // 3 * 29, columna, 25)
            for i in range(6)
        ]
        self.confirmar = pygame.Rect(x, y + 445, ancho, 34)

    def abrir(self):
        self.puente = None
        self.origen = None
        self._limpiar_seleccion()
        self.actualizar()

    def _opciones(self):
        return [
            nombre for nombre, datos in self.transporte.ge.conexiones.items()
            if datos["tipo"] == "puente" and (not datos["habilitada"] or nombre == self.puente)
        ]

    def hay_puentes_pendientes(self):
        return any(
            datos["tipo"] == "puente" and not datos["habilitada"]
            and nombre not in self.transporte.reparaciones
            for nombre, datos in self.transporte.ge.conexiones.items()
        )

    def actualizar(self):
        opciones = self._opciones()
        if self.puente is None and opciones:
            pendientes = (nombre for nombre in opciones if nombre not in self.transporte.reparaciones)
            self._elegir_puente(next(pendientes, opciones[0]))

    def _extremos(self):
        datos = self.transporte.ge.conexiones[self.puente]
        return datos["origen"], datos["destino"]

    def _limpiar_seleccion(self):
        self.seleccion.clear()
        self.scroll = 0
        self.aviso = ""

    def _elegir_puente(self, nombre):
        self.puente = nombre
        self.origen = max(
            self._extremos(),
            key=lambda punto: (len(self._disponibles(punto)), punto == self.transporte.base),
        )
        self._limpiar_seleccion()

    def _disponibles(self, extremo):
        return self.transporte.disponibles_en(extremo) if extremo is not None else []

    def _permite_elegir_equipo(self):
        return (
            self.puente is not None
            and not self.transporte.ge.conexiones[self.puente]["habilitada"]
            and self.puente not in self.transporte.reparaciones
        )

    def _visibles(self):
        soldados = self._disponibles(self.origen)
        self.scroll = min(self.scroll, max(0, len(soldados) - len(self.casillas)))
        return soldados[self.scroll : self.scroll + len(self.casillas)]

    def desplazar(self, cantidad):
        self.scroll = max(0, self.scroll - cantidad)
        self._visibles()

    def clic(self, posicion):
        self.actualizar()
        if self.puente is None:
            return
        opciones = self._opciones()
        if len(opciones) > 1:
            for rect, avance in ((self.anterior, -1), (self.siguiente, 1)):
                if rect.collidepoint(posicion):
                    indice = opciones.index(self.puente)
                    self._elegir_puente(opciones[(indice + avance) % len(opciones)])
                    return
        if not self._permite_elegir_equipo():
            return
        for extremo, rect in zip(self._extremos(), self.lados):
            if rect.collidepoint(posicion):
                if extremo != self.origen:
                    self.origen = extremo
                    self._limpiar_seleccion()
                return
        for soldado, rect in zip(self._visibles(), self.casillas):
            if rect.collidepoint(posicion):
                self.aviso = ""
                if soldado.id in self.seleccion:
                    self.seleccion.remove(soldado.id)
                elif len(self.seleccion) < self._requisitos()["personas"]:
                    self.seleccion.add(soldado.id)
                else:
                    self.aviso = "Desmarca un soldado para cambiar el equipo."
                return
        if self.confirmar.collidepoint(posicion) and self.estado_orden()[0]:
            try:
                self.transporte.reparar_puente(self.puente, self.origen, sorted(self.seleccion))
            except ValueError as error:
                self.aviso = str(error)
            else:
                self._limpiar_seleccion()

    def _requisitos(self):
        return self.transporte.ge.conexiones[self.puente]["reparacion"]

    def estado_orden(self):
        if self.puente is None:
            return False, "Solo se pueden reparar puentes derrumbados al cruzar en moto."
        reparacion = self.transporte.reparaciones.get(self.puente)
        if reparacion is not None:
            restante = max(0, reparacion["fin"] - self.motor.reloj.tiempo)
            return False, f"{self.puente} en reparación · Faltan {restante:.1f} s para reabrir."
        if self.transporte.ge.conexiones[self.puente]["habilitada"]:
            return False, f"{self.puente} reabrió. Los soldados regresaron a su extremo."
        requisitos = self._requisitos()
        requeridos = requisitos["personas"]
        if len(self._disponibles(self.origen)) < requeridos:
            return False, f"Faltan soldados en {self.origen}. Elige el otro extremo o envía refuerzos."
        if len(self.seleccion) < requeridos:
            faltan = requeridos - len(self.seleccion)
            mensaje = "Marca 1 soldado más." if faltan == 1 else f"Marca {faltan} soldados."
            return False, mensaje
        try:
            self.transporte.preparar_reparacion(self.puente, self.origen, sorted(self.seleccion))
        except ValueError as error:
            return False, str(error)
        return True, f"Equipo listo. Los soldados volverán a {self.origen} al terminar."

    def dibujar(self, pantalla, fuente):
        self.actualizar()
        x, y, ancho = self.panel.x + 16, self.panel.y, self.panel.width - 32
        texto(pantalla, fuente, "Reparar puente", (x, y + 56))
        boton(pantalla, fuente, self.volver, "Volver a envíos", False)
        if self.puente is not None:
            opciones = self._opciones()
            indice = opciones.index(self.puente) + 1
            texto(pantalla, fuente, f"1. Puente seleccionado · {indice}/{len(opciones)}", (x, y + 93))
            extremos = self._extremos()
            texto(pantalla, fuente, f"{self.puente} · {' ↔ '.join(extremos)}", (x, y + 118))
            if len(opciones) > 1:
                boton(pantalla, fuente, self.anterior, "‹ Puente anterior", False)
                boton(pantalla, fuente, self.siguiente, "Puente siguiente ›", False)
        else:
            texto(pantalla, fuente, "No hay puentes caídos.", (x, y + 108))
        if self._permite_elegir_equipo():
            texto(pantalla, fuente, "2. Elige desde qué extremo trabajar", (x, y + 187))
            for extremo, rect in zip(extremos, self.lados):
                etiqueta = f"{extremo} · {len(self._disponibles(extremo))} disp."
                boton(pantalla, fuente, rect, etiqueta, self.origen == extremo)
            necesarios = self._requisitos()["personas"]
            ayuda = " · Rueda" if len(self._disponibles(self.origen)) > len(self.casillas) else ""
            texto(pantalla, fuente, f"3. Marca trabajadores · {len(self.seleccion)}/{necesarios}{ayuda}", (x, y + 253))
            abreviaturas = {"infanteria": "Inf.", "francotirador": "Franc.", "artillero": "Art."}
            for soldado, rect in zip(self._visibles(), self.casillas):
                casilla(
                    pantalla, fuente, rect, f"{soldado.id} {abreviaturas[soldado.tipo]}",
                    soldado.id in self.seleccion,
                )
            duracion = self._requisitos()["duracion"]
            texto(pantalla, fuente, f"Tiempo de reparación: {duracion:g} s", (x, y + 338))
        lista, mensaje = self.estado_orden()
        pygame.draw.rect(pantalla, "#E4EEE5" if lista else "#F3F1EB",
                         (x, y + 365, ancho, 72), border_radius=8)
        for i, linea in enumerate(ajustar_lineas(mensaje, fuente, ancho - 22)):
            texto(pantalla, fuente, linea, (x + 11, y + 375 + i * 19))
        boton(pantalla, fuente, self.confirmar, "Confirmar reparación", lista, habilitado=lista)
        if self.aviso:
            for i, linea in enumerate(ajustar_lineas(self.aviso, fuente, ancho)[:2]):
                texto(pantalla, fuente, linea, (x, y + 487 + i * 19), "#9A3844")
