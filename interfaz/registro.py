import pygame

from interfaz.componentes import ajustar_lineas, boton, texto


ESTILOS = {
    "operacion": ("#3E6651", "#EDF3EA"),
    "ruta": ("#365B74", "#EDF2F5"),
    "aviso": ("#80501D", "#FBF0DE"),
    "rechazo": ("#9C423F", "#FAEEEA"),
    "combate": ("#675079", "#F2EDF5"),
    "resultado": ("#314938", "#E8EFE3"),
}

ETIQUETAS = {
    "COMPRA": ("Compra", "operacion"),
    "COMPRA_RECHAZADA": ("Compra rechazada", "rechazo"),
    "ORDEN_RECHAZADA": ("Orden rechazada", "rechazo"),
    "TORRE_LLENA": ("Torre llena", "rechazo"),
    "TRASLADO": ("Traslado", "operacion"),
    "TRASLADO_LLEGO": ("Traslado completado", "operacion"),
    "INCORPORACION": ("Soldado en torre", "operacion"),
    "DESEMBARCO": ("Desembarco", "operacion"),
    "REDISTRIBUCION_VUELO": ("Redirección del vuelo", "ruta"),
    "RUTA_TRASLADO": ("Ruta de traslado", "ruta"),
    "TRAMO": ("Ruta del convoy", "ruta"),
    "LLEGADA": ("Llegada del convoy", "ruta"),
    "ESPERA_RUTA": ("Traslado en espera", "aviso"),
    "PUENTE_DESGASTE": ("Desgaste de puente", "aviso"),
    "PUENTE_CAIDO": ("Puente derrumbado", "rechazo"),
    "REPARACION": ("Reparación en curso", "aviso"),
    "PUENTE_REABIERTO": ("Puente reabierto", "operacion"),
    "ATAQUE": ("Ataque", "combate"),
    "BAJA": ("Máquina destruida", "combate"),
    "FIN": ("Fin de partida", "resultado"),
}


class RegistroPartida:
    def __init__(self):
        self.filas = []
        self.scroll = 0
        self._clave = None

    def volver_al_inicio(self):
        self.scroll = 0

    def actualizar(self, ordenes, solo_operaciones, fuente, ancho):
        eventos = ordenes.motor.eventos
        clave = len(eventos), len(ordenes.rechazos), solo_operaciones, ancho
        if clave == self._clave:
            return
        entradas = [(i, 1, evento) for i, evento in enumerate(eventos)]
        entradas.extend((i, 0, evento) for i, evento in ordenes.rechazos)
        entradas.sort(key=lambda entrada: entrada[:2], reverse=True)
        anteriores = len(self.filas)
        self.filas = []
        for _, _, evento in entradas:
            tipo = evento["tipo"]
            if solo_operaciones and tipo == "ATAQUE":
                continue
            nombre, estilo = ETIQUETAS.get(tipo, (tipo.replace("_", " ").capitalize(), "ruta"))
            if tipo == "FIN" and evento.get("datos", {}).get("resultado") == "Derrota":
                estilo = "rechazo"
            lineas = ajustar_lineas(evento["detalle"], fuente, ancho - 22)
            self.filas.append((evento["tiempo"], nombre, estilo, lineas))
        if self.scroll and self._clave and self._clave[2] == solo_operaciones:
            self.scroll += len(self.filas) - anteriores
        self._clave = clave

    @staticmethod
    def _zona(panel):
        return pygame.Rect(panel.x + 16, panel.y + 109, panel.width - 32, max(0, panel.height - 142))

    @staticmethod
    def _alto(fila):
        return 36 + 19 * len(fila[3])

    def _limite_scroll(self, zona):
        disponible = zona.height
        limite = len(self.filas)
        for fila in reversed(self.filas):
            disponible -= self._alto(fila) + 6
            if disponible < -6:
                break
            limite -= 1
        return max(0, min(limite, len(self.filas) - 1))

    def desplazar(self, cantidad, panel):
        self.scroll = max(0, min(self.scroll - cantidad, self._limite_scroll(self._zona(panel))))

    def dibujar(self, pantalla, fuente, panel, filtro, solo_operaciones):
        etiqueta = "Mostrar también ataques" if solo_operaciones else "Ocultar ataques"
        boton(pantalla, fuente, filtro, etiqueta, not solo_operaciones)
        zona = self._zona(panel)
        if not self.filas:
            texto(pantalla, fuente, "Todavía no hay eventos.", zona.topleft)
            return
        limite = self._limite_scroll(zona)
        self.scroll = min(self.scroll, limite)
        clip = pantalla.get_clip()
        pantalla.set_clip(clip.clip(zona))
        y = zona.y
        ultima = self.scroll
        for fila in self.filas[self.scroll:]:
            tiempo, nombre, estilo, lineas = fila
            tarjeta = pygame.Rect(zona.x, y, zona.width, self._alto(fila))
            if tarjeta.bottom > zona.bottom and y > zona.y:
                break
            color, fondo = ESTILOS[estilo]
            pygame.draw.rect(pantalla, fondo, tarjeta, border_radius=6)
            pygame.draw.rect(pantalla, color, (tarjeta.x, y + 6, 3, tarjeta.height - 12), border_radius=2)
            marca = fuente.render(nombre, True, "white")
            insignia = marca.get_rect(topleft=(tarjeta.x + 14, y + 5)).inflate(10, 0)
            pygame.draw.rect(pantalla, color, insignia, border_radius=4)
            pantalla.blit(marca, marca.get_rect(center=insignia.center))
            reloj = fuente.render(f"{tiempo:.2f} s", True, "#415345")
            pantalla.blit(reloj, reloj.get_rect(topright=(tarjeta.right - 10, y + 5)))
            for i, linea in enumerate(lineas):
                texto(pantalla, fuente, linea, (tarjeta.x + 11, y + 29 + 19 * i))
            ultima += 1
            y = tarjeta.bottom + 6
            if y >= zona.bottom:
                break
        pantalla.set_clip(clip)
        if limite:
            texto(pantalla, fuente, f"Rueda para recorrer · {self.scroll + 1}–{ultima} de {len(self.filas)}",
                  (zona.x, panel.bottom - 25))
