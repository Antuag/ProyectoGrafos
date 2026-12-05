from math import hypot

from modelo.peligro import punto_medio
from simulacion.eventos import PRIORIDAD_EXTERNO


class Transporte:
    """Schedule movements and bridge repairs on the match clock."""

    def __init__(self, motor, ge, helicoptero):
        self.motor = motor
        self.ge = ge
        self.base = next(
            (vertice for vertice, p in ge.posiciones.items() if p["tipo"] == "base"),
            None,
        )
        self.helicoptero = helicoptero
        self.usos_restantes = helicoptero["usos"] if helicoptero else 0
        self.viajes = {}
        self.reparaciones = {}
        self.motos_en_destino = {}
        self.soldados_trasladados = set()
        self._ocupados = set()
        self._siguiente_viaje = 1
        motor.registrar_manejador("LLEGADA_TRASLADO", self._llegada)
        motor.registrar_manejador("CONTINUAR_TRASLADO", self._continuar_tierra)
        motor.registrar_manejador("FIN_REPARACION", self._terminar_reparacion)

    def disponibles_en(self, vertice):
        return [
            soldado for soldado in self.motor.soldados
            if soldado.id not in self._ocupados
            and (soldado.torre.vertice if soldado.torre else self.base) == vertice
        ]

    def _validar_partida(self):
        if not self.motor.iniciada or self.motor.detenida:
            raise ValueError("Esta orden requiere una partida en curso.")

    def _pasajeros(self, origen, ids, minimo, maximo):
        if not self.ge.buscar_vertice(origen):
            raise ValueError("El origen no existe en GE.")
        if not minimo <= len(ids) <= maximo or len(set(ids)) != len(ids):
            if minimo == maximo == 1:
                raise ValueError("Selecciona un soldado.")
            rango = str(minimo) if minimo == maximo else f"de {minimo} a {maximo}"
            raise ValueError(f"Selecciona {rango} soldados distintos.")
        disponibles = {soldado.id: soldado for soldado in self.disponibles_en(origen)}
        if any(id_s not in disponibles for id_s in ids):
            raise ValueError("Todos los soldados deben estar disponibles en el origen.")
        return [disponibles[id_s] for id_s in ids]

    def _torre_en(self, vertice):
        return next((t for t in self.motor.torres if t.vertice == vertice), None)

    def _ocupar(self, soldados):
        for soldado in soldados:
            self._ocupados.add(soldado.id)
            if soldado.torre is not None:
                soldado.torre.quitar(soldado)
        self.motor._actualizar_defensores()

    def _desembarcar(self, soldados, vertice, llego_de_viaje=True):
        torre = self._torre_en(vertice)
        for soldado in soldados:
            if torre is not None:
                self.motor.incorporar_soldado(soldado, torre)
            self._ocupados.remove(soldado.id)
            if llego_de_viaje:
                self.soldados_trasladados.add(soldado.id)

    def _nuevo_viaje(self, medio, origen, destino, soldados):
        id_viaje = self._siguiente_viaje
        self._siguiente_viaje += 1
        self._ocupar(soldados)
        if medio == "moto" and origen in self.motos_en_destino:
            cantidad, direccion = self.motos_en_destino[origen]
            if cantidad == 1:
                del self.motos_en_destino[origen]
            else:
                self.motos_en_destino[origen] = (cantidad - 1, direccion)
        self.viajes[id_viaje] = {
            "medio": medio, "vertice": origen, "destino": destino,
            "soldados": soldados, "tramo": None, "ruta": [], "espera": False,
            "direccion": (0, 0),
        }
        self.motor._registrar(
            "TRASLADO",
            f"{medio.capitalize()} de {origen} a {destino} con "
            + ", ".join(s.id for s in soldados) + ".",
            {"soldados": [s.id for s in soldados], "medio": medio},
        )
        return id_viaje

    def preparar_tierra(self, medio, origen, destino, ids):
        """Valida el traslado y consulta su ruta sin reservar plazas."""
        self._validar_partida()
        if medio not in ("pie", "moto"):
            raise ValueError("Elige pie o moto para el traslado terrestre.")
        soldados = self._pasajeros(origen, ids, 1, 2 if medio == "moto" else 1)
        torre = self._torre_en(destino)
        if destino == origen:
            raise ValueError("El destino debe ser distinto del origen.")
        if torre is None and destino != self.base:
            raise ValueError(f"No puedes desembarcar en {destino}. Elige Base o una torre construida.")
        ruta = self.motor.rutas_ge.camino_minimo(origen, destino, medio)
        if not ruta.hay_ruta:
            nombre = "a pie" if medio == "pie" else "en moto"
            motivo = f"No hay camino habilitado {nombre} hacia {destino}."
            arista = self.ge.adyacencia[origen].get(destino)
            conexion = self.ge.conexiones.get(arista)
            if conexion and conexion["tipo"] == "puente" and not conexion["habilitada"]:
                motivo += f" {arista} está cerrado."
            if medio == "moto":
                desvio = self.motor.rutas_ge.camino_minimo(origen, destino, "pie")
                if desvio.hay_ruta:
                    motivo += f" Puedes enviar un soldado a pie ({desvio.tiempo:g} s)."
            raise ValueError(motivo)
        if torre is not None:
            plazas = torre.capacidad - torre.ocupados - torre.reservados
            if plazas < len(soldados):
                raise ValueError(
                    f"{destino}: {plazas} plazas libres "
                    f"({torre.ocupados} ocupadas y {torre.reservados} reservadas)."
                )
        return soldados, torre, ruta

    def enviar_tierra(self, medio, origen, destino, ids):
        soldados, torre, ruta = self.preparar_tierra(medio, origen, destino, ids)
        if torre is not None:
            for soldado in soldados:
                torre.reservar_plaza(soldado)
        id_viaje = self._nuevo_viaje(medio, origen, destino, soldados)
        self.viajes[id_viaje]["ruta"] = ruta.ruta
        self.motor._registrar("RUTA_TRASLADO", "Ruta terrestre: " + " → ".join(ruta.ruta))
        self._avanzar_tierra(id_viaje, ruta)
        return id_viaje

    def _programar_tramo(self, id_viaje, destino, duracion, arista=None):
        viaje = self.viajes[id_viaje]
        inicio = self.motor.reloj.tiempo
        a, b = self.ge.posiciones[viaje["vertice"]], self.ge.posiciones[destino]
        viaje["direccion"] = (b["x"] - a["x"], b["y"] - a["y"])
        viaje["tramo"] = {
            "origen": viaje["vertice"], "destino": destino, "inicio": inicio,
            "fin": inicio + duracion, "arista": arista,
        }
        self.motor.programar_evento(inicio + duracion, "LLEGADA_TRASLADO", {"viaje": id_viaje})

    def _avanzar_tierra(self, id_viaje, ruta=None):
        viaje = self.viajes[id_viaje]
        if ruta is None:
            ruta = self.motor.rutas_ge.camino_minimo(
                viaje["vertice"], viaje["destino"], viaje["medio"]
            )
        if not ruta.hay_ruta:
            if not viaje["espera"]:
                self.motor._registrar(
                    "ESPERA_RUTA", f"El traslado espera en {viaje['vertice']} porque no hay ruta."
                )
            viaje["espera"] = True
            return
        if viaje["espera"] or ruta.ruta != viaje["ruta"]:
            motivo = "Se restableció la ruta" if viaje["espera"] else "Cambió la conectividad"
            self.motor._registrar("RUTA_TRASLADO", f"{motivo}: " + " → ".join(ruta.ruta))
        viaje["espera"] = False
        viaje["ruta"] = ruta.ruta
        tramo = ruta.tramos[0]
        self._programar_tramo(id_viaje, tramo.destino, tramo.tiempo, tramo.id_arista)

    def _llegada(self, motor, evento):
        id_viaje = evento.datos["viaje"]
        viaje = self.viajes[id_viaje]
        tramo = viaje["tramo"]
        viaje["vertice"] = tramo["destino"]
        viaje["tramo"] = None
        if viaje["medio"] == "helicoptero":
            self._llegada_vuelo(id_viaje)
            return

        arista = tramo["arista"]
        conexion = self.ge.conexiones[arista]
        if viaje["medio"] == "moto" and conexion["tipo"] == "puente" and conexion["habilitada"]:
            cayo = self.ge.finalizar_cruce_moto(arista)
            detalle = (
                f"{arista} se derrumbó al terminar el cruce en moto."
                if cayo else f"El cruce en moto dejó {arista} en {conexion['resistencia_actual']} de resistencia."
            )
            motor._registrar("PUENTE_CAIDO" if cayo else "PUENTE_DESGASTE", detalle)
        if viaje["vertice"] == viaje["destino"]:
            if viaje["medio"] == "moto":
                destino = viaje["destino"]
                cantidad, _ = self.motos_en_destino.get(destino, (0, None))
                self.motos_en_destino[destino] = (cantidad + 1, viaje["direccion"])
            self._desembarcar(viaje["soldados"], viaje["vertice"])
            motor._registrar("TRASLADO_LLEGO", f"Traslado completado en {viaje['vertice']}.")
            del self.viajes[id_viaje]
        else:
            viaje["ruta"] = viaje["ruta"][1:]
            motor.programar_evento(
                evento.tiempo, "CONTINUAR_TRASLADO", {"viaje": id_viaje},
                prioridad=PRIORIDAD_EXTERNO + 1,
            )

    def _continuar_tierra(self, motor, evento):
        id_viaje = evento.datos["viaje"]
        viaje = self.viajes.get(id_viaje)
        if viaje is not None and viaje["tramo"] is None:
            self._avanzar_tierra(id_viaje)

    def preparar_reparacion(self, id_puente, origen, ids):
        """Valida la reparación sin apartar a los trabajadores."""
        self._validar_partida()
        puente = self.ge.conexiones.get(id_puente)
        if puente is None or puente["tipo"] != "puente":
            raise ValueError("Marca el otro extremo de un puente unido al origen.")
        if puente["habilitada"]:
            raise ValueError(f"{id_puente} sigue habilitado. Solo se reparan puentes derrumbados.")
        if id_puente in self.reparaciones:
            raise ValueError("Ese puente ya se está reparando.")
        if origen not in (puente["origen"], puente["destino"]):
            raise ValueError("Los trabajadores deben estar en un extremo del puente.")
        if "reparacion" not in puente:
            raise ValueError("El puente no tiene configuración de reparación.")
        reglas = puente["reparacion"]
        soldados = self._pasajeros(origen, ids, reglas["personas"], reglas["personas"])
        return soldados, reglas

    def reparar_puente(self, id_puente, origen, ids):
        soldados, reglas = self.preparar_reparacion(id_puente, origen, ids)
        self._ocupar(soldados)
        torre = self._torre_en(origen)
        if torre is not None:
            for soldado in soldados:
                torre.reservar_plaza(soldado)
        inicio = self.motor.reloj.tiempo
        fin = inicio + reglas["duracion"]
        self.reparaciones[id_puente] = {
            "soldados": soldados, "origen": origen, "inicio": inicio, "fin": fin,
        }
        self.motor.programar_evento(fin, "FIN_REPARACION", {"puente": id_puente})
        self.motor._registrar("REPARACION", f"Comenzó la reparación de {id_puente} con {len(soldados)} soldados.")

    def _terminar_reparacion(self, motor, evento):
        id_puente = evento.datos["puente"]
        reparacion = self.reparaciones.pop(id_puente)
        self.ge.finalizar_reparacion(id_puente)
        self._desembarcar(reparacion["soldados"], reparacion["origen"], llego_de_viaje=False)
        motor._registrar("PUENTE_REABIERTO", f"{id_puente} recuperó su resistencia y puede cruzarse.")
        for id_viaje, viaje in self.viajes.items():
            if viaje["espera"]:
                motor.programar_evento(
                    evento.tiempo, "CONTINUAR_TRASLADO", {"viaje": id_viaje},
                    prioridad=PRIORIDAD_EXTERNO + 1,
                )

    def preparar_vuelo(self, origen, destino, ids):
        """Valida el vuelo sin gastar saldo ni consumir un uso."""
        self._validar_partida()
        if self.usos_restantes == 0:
            raise ValueError("El helicóptero agotó sus usos.")
        if any(v["medio"] == "helicoptero" for v in self.viajes.values()):
            raise ValueError("El helicóptero ya está en vuelo.")
        if destino == origen or not self.ge.buscar_vertice(destino):
            raise ValueError("El vuelo requiere otro vértice de GE como destino.")
        soldados = self._pasajeros(origen, ids, 1, 4)
        costo = self.helicoptero["costo"]
        if costo > self.motor.presupuesto.disponible:
            raise ValueError(
                f"El vuelo cuesta {costo:g} y hay {self.motor.presupuesto.disponible:g} disponibles."
            )
        return soldados, costo, self._duracion_vuelo(origen, destino)

    def enviar_helicoptero(self, origen, destino, ids):
        soldados, costo, _ = self.preparar_vuelo(origen, destino, ids)
        if costo > 0:
            reserva = self.motor.reservar_dinero(costo, "Vuelo de helicóptero")
            self.motor.confirmar_reserva(reserva)
        self.usos_restantes -= 1
        id_viaje = self._nuevo_viaje("helicoptero", origen, destino, soldados)
        self._volar(id_viaje, destino)
        return id_viaje

    def _distancia(self, origen, destino):
        a = self.ge.posiciones[origen]
        b = self.ge.posiciones[destino]
        return hypot(a["x"] - b["x"], a["y"] - b["y"])

    def _duracion_vuelo(self, origen, destino):
        return self._distancia(origen, destino) / self.helicoptero["velocidad"]

    def _volar(self, id_viaje, destino):
        viaje = self.viajes[id_viaje]
        torre = self._torre_en(destino)
        reservados = []
        if torre is not None:
            for soldado in viaje["soldados"]:
                if torre.reservar_plaza(soldado):
                    reservados.append(soldado)
        viaje["reservados"] = reservados
        duracion = self._duracion_vuelo(viaje["vertice"], destino)
        self._programar_tramo(id_viaje, destino, duracion)

    def _llegada_vuelo(self, id_viaje):
        viaje = self.viajes[id_viaje]
        vertice = viaje["vertice"]
        bajan = viaje["soldados"] if vertice == self.base else viaje["reservados"]
        torre = self._torre_en(vertice)
        if torre is not None:
            for soldado in viaje["soldados"]:
                if soldado not in bajan and torre.reservar_plaza(soldado):
                    bajan.append(soldado)
        if bajan:
            self._desembarcar(bajan, vertice)
            ids = ", ".join(s.id for s in bajan)
            self.motor._registrar("DESEMBARCO", f"Helicóptero dejó a {ids} en {vertice}.")
        viaje["soldados"] = [s for s in viaje["soldados"] if s not in bajan]
        if not viaje["soldados"]:
            del self.viajes[id_viaje]
            return

        candidatas = [t for t in self.motor.torres if t.vertice != vertice and t.hay_espacio]
        if candidatas:
            torre = min(candidatas, key=lambda t: (self._distancia(vertice, t.vertice), t.id))
            destino = torre.vertice
            motivo = f"Se llevan los excedentes a {destino}, la torre libre más cercana."
        else:
            destino = self.base
            motivo = "No hay plazas libres. El helicóptero retorna a la base."
        self.motor._registrar("REDISTRIBUCION_VUELO", motivo)
        self._volar(id_viaje, destino)

    def estado(self, tiempo):
        traslados = []
        for viaje in self.viajes.values():
            p = self.ge.posiciones[viaje["vertice"]]
            x, y = p["x"], p["y"]
            dx, dy = viaje["direccion"]
            tramo = viaje["tramo"]
            if tramo is not None:
                duracion = tramo["fin"] - tramo["inicio"]
                avance = min(1, (tiempo - tramo["inicio"]) / duracion) if duracion else 1
                x += dx * avance
                y += dy * avance
            traslados.append({
                "x": x, "y": y, "medio": viaje["medio"], "espera": viaje["espera"],
                "soldados": [s.id for s in viaje["soldados"]], "direccion": (dx, dy),
            })
        reparaciones = []
        for id_puente, reparacion in self.reparaciones.items():
            x, y = punto_medio(self.ge, id_puente)
            reparaciones.append({
                "puente": id_puente, "x": x, "y": y,
                "restante": max(0, reparacion["fin"] - tiempo),
            })
        return traslados, reparaciones
