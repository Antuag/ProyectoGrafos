from typing import NamedTuple

import pygame

from interfaz.componentes import ajustar_lineas, boton, casilla, texto, vertice_en_clic
from interfaz.reparaciones_ge import ReparacionesGE
from modelo.catalogo import SOLDADOS


NOMBRES_SOLDADO = {
    "infanteria": "Infantería",
    "francotirador": "Francotirador",
    "artillero": "Artillero",
}
NOMBRES_ORDEN = {
    "pie": "A pie", "moto": "Moto", "helicoptero": "Helicóptero", "reparar": "Reparar",
}


class VistaOrden(NamedTuple):
    mensaje: str
    valida: bool = False
    aristas: tuple = ()


class OrdenesGE:
    """Prepara una orden en GE y la ejecuta cuando el jugador confirma."""

    def __init__(self, motor, panel, iconos=None):
        self.iconos = iconos or {}
        self.motor = motor
        self.origen = motor.transporte.base
        self.destino = None
        self.modo = "destino"
        self.medio = None
        self.reparando = False
        self.reparaciones = ReparacionesGE(motor, panel)
        self.seleccion = set()
        self.scroll = 0
        self.tipo_compra = None
        self.aviso_compra = ""
        self.compra_aceptada = False
        self.aviso = ""
        self.aceptada = False
        self.rechazos = []
        self.origen_ruta = self.origen
        self.destino_ruta = None
        self.modo_ruta = "destino"
        self._clave_rutas = None
        self._rutas = {}
        self._clave_vistas = None
        self._vistas = {}
        self.ajustar_panel(panel)

    def ajustar_panel(self, panel):
        self.panel = panel
        self.reparaciones.ajustar_panel(panel)
        x, y = panel.x + 16, panel.y
        ancho = panel.width - 32
        mitad = (ancho - 8) // 2
        self.cambiar_origen = pygame.Rect(x + ancho - 130, y + 178, 130, 27)
        self.marcar_ruta = {
            "origen": pygame.Rect(x, y + 97, mitad, 30),
            "destino": pygame.Rect(x + mitad + 8, y + 97, mitad, 30),
        }
        self.usar_ruta = {
            "pie": pygame.Rect(x, panel.bottom - 62, mitad, 32),
            "moto": pygame.Rect(x + mitad + 8, panel.bottom - 62, mitad, 32),
        }
        self.lineas_consulta = max(1, (panel.height - 250) // 22)
        self.compras = {
            tipo: pygame.Rect(x, y + 74 + i * 27, ancho - 108, 24)
            for i, tipo in enumerate(SOLDADOS)
        }
        self.confirmar_compra = pygame.Rect(x + ancho - 100, y + 74, 100, 78)
        columna = (ancho - 12) // 3
        self.soldados = [
            pygame.Rect(x + i % 3 * (columna + 6), y + 228 + i // 3 * 26, columna, 24)
            for i in range(6)
        ]
        self.confirmar = pygame.Rect(x, y + 446, ancho, 34)
        self.ordenes = {}
        for medio, proporcion in (("pie", 0.18), ("moto", 0.18), ("helicoptero", 0.35), ("reparar", 0.29)):
            ancho_boton = int((ancho - 24) * proporcion)
            if medio == "reparar":
                x += 6
            self.ordenes[medio] = pygame.Rect(x, y + 303, ancho_boton, 29)
            x += ancho_boton + 6

    def _disponibles(self):
        return self.motor.transporte.disponibles_en(self.origen)

    def _visibles(self):
        disponibles = self._disponibles()
        self.scroll = min(self.scroll, max(0, len(disponibles) - len(self.soldados)))
        return disponibles[self.scroll : self.scroll + len(self.soldados)]

    def desplazar(self, cantidad):
        if self.reparando:
            self.reparaciones.desplazar(cantidad)
            return
        maximo = max(0, len(self._disponibles()) - len(self.soldados))
        self.scroll = max(0, min(self.scroll - cantidad, maximo))

    def abrir_consulta(self):
        self.origen_ruta = self.origen
        self.destino_ruta = self.destino
        self.modo_ruta = "destino" if self.destino_ruta is None else None

    def clic_ruta(self, posicion, centros, puentes):
        for medio, rect in self.usar_ruta.items():
            if rect.collidepoint(posicion):
                rutas = self.consultar_rutas(puentes)
                if not self._puede_usar_ruta(medio, rutas):
                    return False
                if self.origen != self.origen_ruta:
                    self.seleccion.clear()
                    self.scroll = 0
                self.origen = self.origen_ruta
                self.destino = self.destino_ruta
                self.medio = medio
                self.modo = "destino"
                self.reparando = False
                # A walking order requires exactly one soldier.
                if medio == "pie" and len(self.seleccion) > 1:
                    self.seleccion.clear()
                return True
        for modo, rect in self.marcar_ruta.items():
            if rect.collidepoint(posicion):
                self.modo_ruta = modo
                return False
        vertice = vertice_en_clic(posicion, centros)
        if vertice is None:
            return False
        if self.modo_ruta == "origen":
            self.origen_ruta = vertice
            self.modo_ruta = "destino" if self.destino_ruta in (None, vertice) else None
        else:
            self.destino_ruta = vertice
            self.modo_ruta = "destino" if vertice == self.origen_ruta else None
        return False

    def _permite_orden_en(self, vertice):
        return vertice == self.motor.transporte.base or any(
            torre.vertice == vertice for torre in self.motor.torres
        )

    def _puede_usar_ruta(self, medio, rutas):
        return (
            self.modo_ruta != "origen" and medio in rutas and rutas[medio].hay_ruta
            and self._permite_orden_en(self.origen_ruta) and self._permite_orden_en(self.destino_ruta)
        )

    def clic(self, posicion, centros):
        if self.reparando:
            if self.reparaciones.volver.collidepoint(posicion):
                self.reparando = False
            else:
                self.reparaciones.clic(posicion)
            return
        for tipo, rect in self.compras.items():
            if rect.collidepoint(posicion):
                if self.tipo_compra != tipo:
                    self.tipo_compra = tipo
                    self.aviso_compra = ""
                return
        if self.confirmar_compra.collidepoint(posicion):
            if self.tipo_compra is not None:
                self._comprar(self.tipo_compra)
            return
        if self.cambiar_origen.collidepoint(posicion):
            self.modo = "destino" if self.modo == "origen" else "origen"
            return
        for rect, soldado in zip(self.soldados, self._visibles()):
            if rect.collidepoint(posicion):
                if soldado.id in self.seleccion:
                    self.seleccion.remove(soldado.id)
                else:
                    self.seleccion.add(soldado.id)
                return
        for medio, rect in self.ordenes.items():
            if rect.collidepoint(posicion):
                if medio == "reparar":
                    self.reparando = True
                    self.reparaciones.abrir()
                else:
                    self.medio = medio
                    self.modo = "destino"
                return
        if self.confirmar.collidepoint(posicion):
            if self.vista_orden().valida:
                self._enviar(self.medio)
            return
        vertice = vertice_en_clic(posicion, centros)
        if vertice is None:
            return
        if self.modo == "origen":
            if self.origen != vertice:
                self.origen = vertice
                self.destino = None
                self.scroll = 0
                self.seleccion.clear()
            self.modo = "destino"
        else:
            self.destino = vertice

    def _comprar(self, tipo):
        soldado = self.motor.comprar_soldado(tipo)
        nombre = NOMBRES_SOLDADO[tipo]
        costo = SOLDADOS[tipo].costo
        self.compra_aceptada = soldado is not None
        if soldado is None:
            self.aviso_compra = f"Saldo insuficiente para {nombre.lower()} ({costo:g})."
            return
        self.aviso_compra = f"Compraste {soldado.id} · {nombre} por {costo:g}."
        if self.origen == self.motor.transporte.base:
            self.scroll = max(0, len(self._disponibles()) - len(self.soldados))

    def consultar_rutas(self, puentes):
        if self.destino_ruta is None or self.destino_ruta == self.origen_ruta:
            return {}
        clave = (
            self.origen_ruta, self.destino_ruta,
            tuple((id_p, puente.habilitada, puente.resistencia_actual) for id_p, puente in puentes.items()),
        )
        if clave != self._clave_rutas:
            self._rutas = self.motor.rutas_ge.rutas_por_medio(self.origen_ruta, self.destino_ruta)
            self._clave_rutas = clave
        return self._rutas

    def _preparar(self, destino, ids):
        transporte = self.motor.transporte
        try:
            if self.medio == "helicoptero":
                _, costo, duracion = transporte.preparar_vuelo(self.origen, destino, ids)
                detalle = (
                    f"Primer tramo: {duracion:.1f} s · Costo: {costo:g} · "
                    f"Usos: {transporte.usos_restantes}."
                )
                if destino != transporte.base:
                    detalle += " Si faltan plazas, el vuelo continúa a otra torre o a Base."
                return VistaOrden(detalle, True)
            _, torre, ruta = transporte.preparar_tierra(self.medio, self.origen, destino, ids)
            detalle = f"Duración estimada: {ruta.tiempo:g} s."
            if torre is not None:
                plazas = torre.capacidad - torre.ocupados - torre.reservados
                detalle += f" {destino} tiene {plazas} plazas libres. Se reservarán {len(ids)}."
            return VistaOrden(detalle, True, tuple(tramo.id_arista for tramo in ruta.tramos))
        except ValueError as error:
            return VistaOrden(str(error))

    def _vistas_destino(self):
        if not self.seleccion or self.medio is None or self.modo == "origen":
            return {}
        # Las operaciones del motor registran los cambios de saldo, plazas y puentes.
        ids = sorted(self.seleccion)
        clave = (self.origen, self.medio, tuple(ids), len(self.motor.eventos), self.motor.detenida)
        if clave != self._clave_vistas:
            self._vistas = {
                vertice: self._preparar(vertice, ids)
                for vertice in self.motor.transporte.ge.posiciones
            }
            self._clave_vistas = clave
        return self._vistas

    def destinos_disponibles(self):
        return {destino for destino, vista in self._vistas_destino().items() if vista.valida}

    def vista_orden(self):
        if self.modo == "origen":
            return VistaOrden("Marca en el mapa el lugar donde están tus soldados.")
        if not self.seleccion:
            if self.medio == "pie":
                return VistaOrden(f"Selecciona un soldado de {self.origen} para enviarlo a pie.")
            return VistaOrden("Selecciona soldados en la lista del origen.")
        if self.medio is None:
            return VistaOrden("Elige cómo moverlos o selecciona Reparar.")
        if self.destino is None:
            if self.destinos_disponibles():
                return VistaOrden("Marca en el mapa uno de los puntos con aro verde.")
            return VistaOrden("Ningún punto admite esta orden. Marca uno para ver el motivo.")
        return self._vistas_destino()[self.destino]

    def _enviar(self, medio):
        transporte = self.motor.transporte
        ids = sorted(self.seleccion)
        try:
            if medio == "helicoptero":
                transporte.enviar_helicoptero(self.origen, self.destino, ids)
                respuesta = f"Vuelo a {self.destino} con {len(ids)} soldados. Quedan {transporte.usos_restantes} usos."
            else:
                transporte.enviar_tierra(medio, self.origen, self.destino, ids)
                salida = "1 soldado sale" if len(ids) == 1 else f"{len(ids)} soldados salen"
                respuesta = f"{salida} hacia {self.destino} ({NOMBRES_ORDEN[medio].lower()})."
                if self.destino != transporte.base:
                    respuesta += f" Plazas reservadas: {len(ids)}."
        except ValueError as error:
            self._rechazar(NOMBRES_ORDEN[medio], str(error))
        else:
            self.aceptada = True
            self.aviso = respuesta
            self.seleccion.clear()

    def _rechazar(self, orden, motivo):
        self.aceptada = False
        self.aviso = motivo
        self.rechazos.append((len(self.motor.eventos), {
            "tiempo": self.motor.reloj.tiempo,
            "tipo": "ORDEN_RECHAZADA",
            "detalle": f"{orden}: {motivo}",
        }))

    def dibujar_consulta(self, pantalla, fuente, rutas, lineas, scroll):
        x, y = self.panel.x + 16, self.panel.y
        destino = self.destino_ruta or "sin elegir"
        texto(pantalla, fuente, f"Origen: {self.origen_ruta}", (x, y + 51))
        texto(pantalla, fuente, f"Destino: {destino}", (x, y + 73))
        for modo, rect in self.marcar_ruta.items():
            boton(pantalla, fuente, rect, f"Elegir {modo}", modo == self.modo_ruta)
        if self.modo_ruta:
            texto(pantalla, fuente, f"Haz clic en el {self.modo_ruta} del mapa.", (x, y + 127))
        for i, linea in enumerate(lineas[scroll : scroll + self.lineas_consulta]):
            color = {"A pie · verde en el mapa": "#20654D", "Moto · azul en el mapa": "#285A91"}.get(linea, "#24453D")
            texto(pantalla, fuente, linea, (x, y + 147 + i * 22), color)

        if self.modo_ruta == "origen":
            ayuda = "Marca el origen para continuar."
        elif not rutas:
            ayuda = "Puedes usar una ruta cuando marques dos puntos distintos."
        elif not self._permite_orden_en(self.origen_ruta) or not self._permite_orden_en(self.destino_ruta):
            ayuda = "Para enviar, ambos puntos deben ser Base o torres construidas."
        elif any(ruta.hay_ruta for ruta in rutas.values()):
            ayuda = "Elige una ruta. Selecciona los soldados y confirma en Órdenes."
        else:
            ayuda = "Ningún medio tiene un camino habilitado hacia este destino."
        for i, linea in enumerate(ajustar_lineas(ayuda, fuente, self.panel.width - 32)):
            texto(pantalla, fuente, linea, (x, self.panel.bottom - 103 + i * 18))
        for medio, rect in self.usar_ruta.items():
            habilitada = self._puede_usar_ruta(medio, rutas)
            boton(
                pantalla, fuente, rect, f"Preparar {NOMBRES_ORDEN[medio].lower()}",
                habilitada, habilitado=habilitada,
            )
        if len(lineas) > self.lineas_consulta:
            texto(pantalla, fuente, "Usa la rueda para ver más detalles", (x, self.panel.bottom - 25))

    def _dibujar_tienda(self, pantalla, fuente, sugerencia):
        x, y = self.panel.x + 16, self.panel.y
        texto(pantalla, fuente, "Reclutar en Base", (x, y + 51))
        for tipo, rect in self.compras.items():
            nombre = NOMBRES_SOLDADO[tipo]
            elegida = tipo == self.tipo_compra
            fondo = "#36533E" if elegida else "#E8EDDF"
            tinta = "white" if elegida else "#253E31"
            pygame.draw.rect(pantalla, fondo, rect, border_radius=4)
            if elegida:
                pygame.draw.rect(pantalla, "#DDB65B", (rect.x, rect.y, 4, rect.height))
            icono = self.iconos.get(tipo)
            if icono is not None:
                pantalla.blit(icono, icono.get_rect(center=(rect.x + 22, rect.centery)))
            etiqueta = fuente.render(nombre, True, tinta)
            pantalla.blit(etiqueta, etiqueta.get_rect(midleft=(rect.x + 42, rect.centery)))
            precio = fuente.render(f"{SOLDADOS[tipo].costo:g}", True, tinta)
            pantalla.blit(precio, precio.get_rect(midright=(rect.right - 9, rect.centery)))
        puede_confirmar = self.tipo_compra is not None
        boton(
            pantalla, fuente, self.confirmar_compra, "Comprar",
            puede_confirmar, habilitado=puede_confirmar,
        )
        if self.aviso_compra:
            color = "#256855" if self.compra_aceptada else "#9A3844"
            texto(pantalla, fuente, self.aviso_compra, (x, y + 154), color)
        else:
            ayuda = "Elige el tipo de soldado."
            if puede_confirmar:
                ayuda = "Pulsa Comprar para reclutar una unidad."
            elif sugerencia == "comprar":
                ayuda = "Elige Infantería para empezar."
            texto(pantalla, fuente, ayuda, (x, y + 154))

    def _dibujar_soldados(self, pantalla, fuente):
        x, y = self.panel.x + 16, self.panel.y
        pygame.draw.line(pantalla, "#ACBAA7", (x, y + 175), (self.panel.right - 16, y + 175))
        texto(pantalla, fuente, f"Orden desde {self.origen}", (x, y + 181))
        boton(
            pantalla, fuente, self.cambiar_origen,
            "Cancelar cambio" if self.modo == "origen" else "Elegir origen",
            self.modo == "origen",
        )
        abreviaturas = {"infanteria": "Inf.", "francotirador": "Franc.", "artillero": "Art."}
        cantidad = len(self.seleccion)
        ayuda = " · Rueda" if len(self._disponibles()) > len(self.soldados) else ""
        texto(pantalla, fuente, f"1. Soldados · Marcados: {cantidad}{ayuda}", (x, y + 206))
        visibles = self._visibles()
        for rect, soldado in zip(self.soldados, visibles):
            casilla(
                pantalla, fuente, rect, f"{soldado.id} {abreviaturas[soldado.tipo]}",
                soldado.id in self.seleccion,
            )
        if not visibles:
            mensaje = "Compra en la tienda para reclutar desde Base." if self.origen == self.motor.transporte.base else "No hay soldados disponibles en este punto."
            texto(pantalla, fuente, mensaje, (x, y + 233))

    def dibujar(self, pantalla, fuente, sugerencia=None):
        if self.reparando:
            self.reparaciones.dibujar(pantalla, fuente)
            return
        x, y = self.panel.x + 16, self.panel.y
        ancho = self.panel.width - 32
        self._dibujar_tienda(pantalla, fuente, sugerencia)
        self._dibujar_soldados(pantalla, fuente)
        texto(pantalla, fuente, "2. Elige transporte o reparación", (x, y + 279))
        for medio, rect in self.ordenes.items():
            boton(pantalla, fuente, rect, NOMBRES_ORDEN[medio], medio == self.medio)
        if self.reparaciones.hay_puentes_pendientes():
            pygame.draw.rect(pantalla, "#B9761F", self.ordenes["reparar"], width=2, border_radius=7)

        vista = self.vista_orden()
        paso = "Marca un destino en el mapa" if self.destino is None else "Revisa el destino y confirma"
        texto(pantalla, fuente, f"3. {paso}", (x, y + 333))
        fondo = "#E4EEE5" if vista.valida else "#F3F1EB"
        detalles = []
        if self.destino is not None and self.modo != "origen":
            resumen = f"{self.origen} → {self.destino} · Unidades: {len(self.seleccion)}"
            if self.medio:
                resumen += " · " + NOMBRES_ORDEN[self.medio]
            detalles.extend(ajustar_lineas(resumen, fuente, ancho - 20))
        detalles += ajustar_lineas(vista.mensaje, fuente, ancho - 20)
        alto_detalle = max(83, 6 + 19 * len(detalles))
        self.confirmar.top = y + 356 + alto_detalle + 7
        pygame.draw.rect(pantalla, fondo, (x, y + 356, ancho, alto_detalle), border_radius=8)
        for i, linea in enumerate(detalles):
            texto(pantalla, fuente, linea, (x + 10, y + 358 + i * 19))

        boton(pantalla, fuente, self.confirmar, "Enviar soldados", vista.valida, habilitado=vista.valida)

        if self.aviso:
            prefijo = "Última acción" if self.aceptada else "Último rechazo"
            color = "#256855" if self.aceptada else "#9A3844"
            lineas = ajustar_lineas(f"{prefijo}: {self.aviso}", fuente, ancho)
            for i, linea in enumerate(lineas[:2]):
                texto(pantalla, fuente, linea, (x, self.confirmar.bottom + 8 + i * 19), color)
