from copy import deepcopy

from modelo import catalogo
from modelo.combate import alcance_efectivo, aplicar_ataque, posicion_torre
from modelo.entidades import Defensor
from modelo.numeros import no_negativo, numero_finito, positivo
from modelo.presupuesto import Presupuesto
from modelo.unidades import Soldado, Torre
from servicios.convoy import ServicioConvoy
from servicios.rutas import ServicioRutas
from simulacion.estado import EstadoPartida
from simulacion.eventos import (
    PRIORIDAD_ATAQUE,
    PRIORIDAD_COMPRA,
    PRIORIDAD_EXTERNO,
    PRIORIDAD_LLEGADA,
    PRIORIDAD_TIEMPO,
    ColaEventos,
)
from simulacion.reloj import Reloj
from simulacion.transporte import Transporte

EVENTO_ATAQUE = "ATAQUE"
EVENTO_LLEGADA = "LLEGADA_CONVOY"
EVENTO_COMPRA = "COMPRA"
EVENTO_LIMITE = "LIMITE_TIEMPO"

VICTORIA_ELIMINACION = "Victoria por eliminación"
DERROTA = "Derrota"
VICTORIA_RESISTENCIA = "Victoria por resistencia"


class MotorPartida:
    """
    Motor de la partida del corte 30 nov – 3 dic.

    Coordina el reloj, la cola de eventos, las compras, las reservas de
    dinero, las llegadas del convoy, los ataques y las recompensas.

    Al terminar, ``resultado`` indica el desenlace y ``motivo_cierre`` su causa.
    """

    def __init__(
        self,
        grafo,
        convoy,
        torres=None,
        presupuesto=None,
        servicio_rutas=None,
        salida=None,
        alpha=0.0,
        usar_peligro=True,
        beta=catalogo.BETA_ALTURA,
        limite_tiempo=catalogo.LIMITE_TIEMPO,
        defensores_extra=None,
        grafo_ge=None,
        soldados_iniciales=None,
        helicoptero=None,
    ):
        if grafo.red != "GM":
            raise ValueError("La partida se corre sobre el grafo GM")
        if grafo_ge is not None and grafo_ge.red != "GE":
            raise ValueError("El grafo elevado debe ser GE")
        if not numero_finito(limite_tiempo) or limite_tiempo <= 0:
            raise ValueError("El límite de tiempo debe ser positivo")
        if not no_negativo(beta):
            raise ValueError("beta debe ser finito y no negativo")

        self.grafo = grafo
        self.rutas_ge = ServicioRutas(grafo_ge) if grafo_ge is not None else None
        self.convoy = convoy
        self.torres = list(torres or [])
        self.presupuesto = presupuesto if presupuesto is not None else Presupuesto(0.0)
        self.alpha = alpha
        self.usar_peligro = usar_peligro
        self.beta = float(beta)
        self.limite_tiempo = float(limite_tiempo)
        self.defensores_extra = list(defensores_extra or [])

        self.salida = salida if salida is not None else self._buscar_tipo("salida")
        if self.salida is None:
            raise ValueError("El grafo GM no tiene una salida")
        if not grafo.buscar_vertice(convoy.posicion):
            raise ValueError("El convoy no está sobre un vértice del grafo")

        self._validar_torres()

        self.rutas = (
            servicio_rutas
            if servicio_rutas is not None
            else ServicioRutas(grafo, alpha=alpha)
        )
        self.servicio_convoy = ServicioConvoy(
            self.rutas, salida=self.salida, usar_peligro=usar_peligro
        )

        self.reloj = Reloj(0.0)
        self.cola = ColaEventos(0.0)
        self.soldados = []
        self._soldados_por_id = {}
        self._torres_por_id = {}
        for torre in self.torres:
            self._torres_por_id[torre.id] = torre
            for soldado in torre.soldados:
                self._registrar_soldado(soldado)

        self._manejadores = {}
        self._eventos = []
        self._orden_ataque = {}
        self._siguiente_soldado = 1
        self._iniciada = False
        self._detenida = False
        self._resultado = None
        self._motivo_cierre = None
        self._ultima_decision = None
        for soldado in soldados_iniciales or []:
            self._registrar_soldado(soldado)
        self.transporte = Transporte(self, grafo_ge, helicoptero) if grafo_ge is not None else None

        self._actualizar_defensores()

    # ------------------------------------------------------------------
    # Queries
    # ------------------------------------------------------------------
    @property
    def iniciada(self):
        return self._iniciada

    @property
    def detenida(self):
        return self._detenida

    @property
    def motivo_cierre(self):
        return self._motivo_cierre

    @property
    def resultado(self):
        return self._resultado

    @property
    def eventos(self):
        return list(self._eventos)

    @property
    def soldados_en_base(self):
        if self.transporte is not None:
            return self.transporte.disponibles_en(self.transporte.base)
        return [soldado for soldado in self.soldados if soldado.torre is None]

    def _buscar_tipo(self, tipo):
        for id_vertice, datos in self.grafo.posiciones.items():
            if datos["tipo"] == tipo:
                return id_vertice
        return None

    def _validar_torres(self):
        ids = [torre.id for torre in self.torres]
        if len(ids) != len(set(ids)):
            raise ValueError("Las torres deben tener IDs únicos")

    def _registrar_soldado(self, soldado):
        existente = self._soldados_por_id.get(soldado.id)
        if existente is not None and existente is not soldado:
            raise ValueError(f"Soldado duplicado: {soldado.id}")
        if existente is None:
            self._soldados_por_id[soldado.id] = soldado
            self.soldados.append(soldado)

    def _resolver_torre(self, torre):
        if isinstance(torre, Torre):
            registrada = self._torres_por_id.get(torre.id)
            return torre if registrada is torre else None
        if isinstance(torre, str):
            return self._torres_por_id.get(torre)
        return None

    # ------------------------------------------------------------------
    # External handlers and scheduling
    # ------------------------------------------------------------------
    def registrar_manejador(self, tipo, funcion):
        """Registra un manejador ``funcion(motor, evento)`` para un tipo."""
        if not isinstance(tipo, str) or not tipo.strip():
            raise ValueError("El tipo de evento debe ser texto no vacío")
        if not callable(funcion):
            raise ValueError("El manejador debe ser invocable")
        self._manejadores[tipo] = funcion

    def programar_evento(self, tiempo, tipo, datos=None, prioridad=None):
        """Programa un evento. Por defecto usa la prioridad externa."""
        if self._detenida:
            return None
        if prioridad is None:
            prioridad = PRIORIDAD_EXTERNO
        return self.cola.programar(
            tiempo=tiempo,
            tipo=tipo,
            datos=datos,
            prioridad=prioridad,
            tiempo_actual=self.reloj.tiempo,
        )

    def reservar_dinero(self, monto, motivo, referencia=None, tiempo=None):
        """Reserva dinero para una operación de Melisa."""
        if self._detenida:
            return None
        return self.presupuesto.reservar(
            monto, motivo, referencia=referencia, tiempo=tiempo
        )

    def confirmar_reserva(self, id_reserva, tiempo=None):
        """Convierte en gasto una reserva de dinero."""
        if self._detenida:
            return False
        return self.presupuesto.confirmar(id_reserva, tiempo=tiempo)

    def liberar_reserva(self, id_reserva, tiempo=None):
        """Devuelve al disponible una reserva de dinero."""
        if self._detenida:
            return False
        return self.presupuesto.liberar(id_reserva, tiempo=tiempo)

    # ------------------------------------------------------------------
    # Budget and purchases
    # ------------------------------------------------------------------
    def _actualizar_defensores(self):
        defensores = []
        for torre in self.torres:
            if not torre.soldados:
                continue
            x, y = posicion_torre(self.grafo, torre)
            for soldado in torre.soldados:
                defensores.append(
                    Defensor(
                        x=x,
                        y=y,
                        dano=soldado.dano,
                        frecuencia=soldado.frecuencia,
                        alcance_efectivo=alcance_efectivo(
                            soldado, torre, self.beta
                        ),
                    )
                )
        defensores.extend(self.defensores_extra)
        self.rutas.defensores = defensores
        return defensores

    def comprar_soldado(self, tipo, tiempo=None):
        """Buy a soldier and place them at the base."""
        if self._detenida:
            return None
        datos = catalogo.datos_soldado(tipo)
        tiempo = self.reloj.tiempo if tiempo is None else tiempo
        if not numero_finito(tiempo) or tiempo < 0:
            raise ValueError("El tiempo de compra debe ser finito y no negativo")

        while f"S{self._siguiente_soldado}" in self._soldados_por_id:
            self._siguiente_soldado += 1
        id_soldado = f"S{self._siguiente_soldado}"
        referencia = f"compra-{tipo}-{self._siguiente_soldado}"
        id_reserva = self.presupuesto.reservar(
            datos.costo,
            f"Compra de {tipo}",
            referencia=referencia,
            tiempo=tiempo,
        )
        if id_reserva is None:
            self._registrar(
                "COMPRA_RECHAZADA",
                f"Saldo insuficiente para {tipo}: cuesta {datos.costo:g}"
                f" y hay {self.presupuesto.disponible:g} disponibles.",
            )
            return None

        self.presupuesto.confirmar(id_reserva, tiempo)

        self._siguiente_soldado += 1
        soldado = Soldado.desde_tipo(id_soldado, tipo)
        self._registrar_soldado(soldado)

        self._registrar(
            "COMPRA",
            f"Soldado {soldado.id} ({tipo}) comprado por {datos.costo:.2f}"
            " y ubicado en la base",
        )
        return soldado

    def programar_compra(self, tipo, tiempo):
        """Programa una compra para que ocurra en ``tiempo``."""
        return self.programar_evento(
            tiempo,
            EVENTO_COMPRA,
            datos={"tipo": tipo},
            prioridad=PRIORIDAD_COMPRA,
        )

    def incorporar_soldado(self, soldado, torre, tiempo=None):
        """Place a soldier in a tower on arrival and schedule their attacks."""
        if self._detenida:
            return False
        torre_objeto = self._resolver_torre(torre)
        if torre_objeto is None:
            raise ValueError("La torre no existe")

        if soldado.torre is not torre_objeto and not torre_objeto.puede_recibir(soldado):
            self._registrar(
                "TORRE_LLENA",
                f"No se pudo ubicar {soldado.id}: {torre_objeto.id} no tiene plazas libres",
            )
            return False

        self._registrar_soldado(soldado)
        if soldado.torre is torre_objeto:
            return True
        torre_objeto.agregar(soldado)

        tiempo = self.reloj.tiempo if tiempo is None else float(tiempo)
        if self._iniciada:
            self._programar_ataque(soldado, torre_objeto, tiempo)
        self._actualizar_defensores()
        self._registrar(
            "INCORPORACION",
            f"Soldado {soldado.id} ubicado en la torre {torre_objeto.id}",
        )
        return True

    def agregar_torre(self, torre):
        """Add a tower before the match starts."""
        if self._iniciada:
            raise ValueError("Las torres se agregan antes de iniciar la partida")
        if not isinstance(torre, Torre):
            raise ValueError("Se esperaba una torre")
        if torre.id in self._torres_por_id:
            raise ValueError(f"La torre {torre.id} ya existe")

        self.torres.append(torre)
        self._torres_por_id[torre.id] = torre
        for soldado in torre.soldados:
            self._registrar_soldado(soldado)
        self._actualizar_defensores()
        return torre

    # ------------------------------------------------------------------
    # Attacks
    # ------------------------------------------------------------------
    def _programar_ataque(self, soldado, torre, desde):
        """Programa el próximo ataque de un soldado desde ``desde``."""
        if soldado.frecuencia <= 0:
            raise ValueError("La frecuencia de ataque debe ser positiva")

        siguiente = float(desde) + 1.0 / soldado.frecuencia
        if siguiente > self.limite_tiempo + 1e-9:
            return None

        orden = self._orden_ataque.get(soldado.id, 0) + 1
        self._orden_ataque[soldado.id] = orden

        return self.cola.programar(
            tiempo=siguiente,
            tipo=EVENTO_ATAQUE,
            datos={
                "soldado": soldado.id,
                "torre": torre.id,
                "orden": orden,
            },
            prioridad=PRIORIDAD_ATAQUE,
            tiempo_actual=self.reloj.tiempo,
        )

    def _manejar_ataque(self, evento):
        datos = evento.datos or {}
        soldado = self._soldados_por_id.get(datos.get("soldado"))
        torre = self._torres_por_id.get(datos.get("torre"))

        if soldado is None or torre is None or soldado.torre is not torre:
            return
        if datos.get("orden") != self._orden_ataque.get(soldado.id):
            return

        eliminadas = aplicar_ataque(
            soldado,
            torre,
            self.convoy,
            self.grafo,
            evento.tiempo,
            self.beta,
        )

        self._registrar(
            "ATAQUE",
            f"{soldado.id} atacó desde {torre.id}",
            datos={
                "soldado": soldado.id,
                "torre": torre.id,
                "eliminadas": [maquina.id for maquina in eliminadas],
            },
        )

        for maquina in eliminadas:
            self.presupuesto.ingresar(
                maquina.recompensa,
                f"Recompensa por {maquina.id}",
                tiempo=evento.tiempo,
                referencia=maquina.id,
            )
            self._registrar(
                "BAJA",
                f"{maquina.id} eliminada; recompensa {maquina.recompensa:.2f}",
                datos={"maquina": maquina.id},
            )

        if self.convoy.todos_muertos():
            self._detener("sin maquinas", VICTORIA_ELIMINACION)
            return

        if not self._detenida:
            self._programar_ataque(soldado, torre, evento.tiempo)

    # ------------------------------------------------------------------
    # Convoy arrivals
    # ------------------------------------------------------------------
    def _comenzar_tramo(self, decision, tiempo):
        if not decision.resultado.tramos:
            self._detener("sin tramo")
            return False

        tramo = decision.resultado.tramos[0]
        if not positivo(tramo.tiempo):
            self._detener("tramo invalido")
            return False

        self.convoy.iniciar_tramo(
            origen=self.convoy.posicion,
            destino=decision.siguiente,
            tiempo_inicio=tiempo,
            duracion=tramo.tiempo,
            id_arista=tramo.id_arista,
        )
        self._ultima_decision = decision

        self._registrar(
            "TRAMO",
            f"Convoy sale de {self.convoy.posicion} hacia {decision.siguiente}. "
            f"{decision.explicacion}",
            datos={
                "origen": self.convoy.posicion,
                "destino": decision.siguiente,
                "id_arista": tramo.id_arista,
                "tiempo": tramo.tiempo,
                "motivo": decision.motivo,
            },
        )

        self.cola.programar(
            tiempo=tiempo + tramo.tiempo,
            tipo=EVENTO_LLEGADA,
            datos={
                "origen": self.convoy.posicion,
                "destino": decision.siguiente,
                "id_arista": tramo.id_arista,
            },
            prioridad=PRIORIDAD_LLEGADA,
            tiempo_actual=self.reloj.tiempo,
        )
        return True

    def _manejar_llegada(self, evento):
        if not self.convoy.en_tramo:
            return

        tramo = self.convoy.tramo
        datos = evento.datos or {}
        if (
            datos.get("origen") != tramo["origen"]
            or datos.get("destino") != tramo["destino"]
        ):
            return

        destino = self.convoy.terminar_tramo()
        self._registrar(
            "LLEGADA",
            f"Convoy llegó a {destino}",
            datos={"vertice": destino},
        )

        if destino == self.salida:
            self._detener("en la salida", DERROTA)
            return

        self._actualizar_defensores()
        decision = self.servicio_convoy.decidir(
            self.convoy.posicion, self.convoy.anterior
        )

        if decision.siguiente is None:
            self._detener(decision.motivo)
            return

        self._comenzar_tramo(decision, evento.tiempo)

    def _manejar_compra(self, evento):
        datos = evento.datos or {}
        self.comprar_soldado(
            datos.get("tipo"),
            tiempo=evento.tiempo,
        )

    def _manejar_limite(self, evento):
        self._detener("limite de tiempo", VICTORIA_RESISTENCIA)

    # ------------------------------------------------------------------
    # Execution
    # ------------------------------------------------------------------
    def _registrar(self, tipo, detalle, datos=None):
        self._eventos.append(
            {
                "tiempo": self.reloj.tiempo,
                "tipo": tipo,
                "detalle": detalle,
                "datos": dict(datos or {}),
            }
        )

    def _detener(self, motivo, resultado=None):
        if self._detenida:
            return
        self._detenida = True
        self._motivo_cierre = motivo
        self._resultado = resultado
        detalle = f"{resultado} ({motivo})" if resultado is not None else motivo
        self._registrar("FIN", detalle, datos={"resultado": resultado, "motivo": motivo})

    def _despachar(self, evento):
        manejadores = {
            EVENTO_ATAQUE: self._manejar_ataque,
            EVENTO_LLEGADA: self._manejar_llegada,
            EVENTO_COMPRA: self._manejar_compra,
            EVENTO_LIMITE: self._manejar_limite,
        }

        manejador = manejadores.get(evento.tipo)
        if manejador is None:
            externo = self._manejadores.get(evento.tipo)
            if externo is None:
                self._registrar(
                    "SIN_MANEJADOR",
                    f"El evento {evento.tipo} no tiene manejador",
                )
            else:
                externo(self, evento)
            return

        manejador(evento)
        externo = self._manejadores.get(evento.tipo)
        if externo is not None and not self._detenida:
            externo(self, evento)

    def iniciar(self):
        """Programa el límite, los ataques iniciales y el primer tramo."""
        if self._iniciada:
            return
        self._iniciada = True

        self.cola.programar(
            tiempo=self.limite_tiempo,
            tipo=EVENTO_LIMITE,
            prioridad=PRIORIDAD_TIEMPO,
            tiempo_actual=self.reloj.tiempo,
        )

        for torre in self.torres:
            for soldado in torre.soldados:
                self._programar_ataque(soldado, torre, self.reloj.tiempo)

        if self.convoy.todos_muertos():
            self._detener("sin maquinas", VICTORIA_ELIMINACION)
            return
        if self.convoy.posicion == self.salida:
            self._detener("en la salida", DERROTA)
            return

        self._actualizar_defensores()
        decision = self.servicio_convoy.decidir(
            self.convoy.posicion, self.convoy.anterior
        )
        if decision.siguiente is None:
            self._detener(decision.motivo)
            return

        self._comenzar_tramo(decision, self.reloj.tiempo)

    def ejecutar(self, max_eventos=10000, hasta=None):
        """
        Procesa eventos hasta que la partida se detenga, se acaben los
        eventos o se alcance ``hasta``.
        """
        if not self._iniciada:
            self.iniciar()
        if self._detenida:
            return 0

        limite = self.limite_tiempo if hasta is None else float(hasta)
        limite = min(limite, self.limite_tiempo)
        if limite < self.reloj.tiempo:
            limite = self.reloj.tiempo

        procesados = 0
        while procesados < max_eventos and not self._detenida:
            proximo = self.cola.cima()
            if proximo is None:
                break

            if proximo.tiempo > limite + 1e-9:
                self.reloj.avanzar_a(max(limite, self.reloj.tiempo))
                break

            evento = self.cola.siguiente()
            self.reloj.avanzar_a(evento.tiempo)
            self._despachar(evento)
            procesados += 1

        if self.cola.vacia() and not self._detenida:
            self._detener("sin eventos")

        return procesados

    def correr(self, hasta=None):
        """Inicia la partida si hace falta y la ejecuta."""
        self.iniciar()
        return self.ejecutar(hasta=hasta)

    # ------------------------------------------------------------------
    # Data for the interface
    # ------------------------------------------------------------------
    def snapshot(self):
        """Return the current state for the interface to draw."""
        posicion = self.convoy.posicion_en(self.reloj.tiempo, self.grafo)
        convoy_estado = self.convoy.estado()
        convoy_estado.update(
            {
                "vertice": posicion["vertice"],
                "x": posicion["x"],
                "y": posicion["y"],
                "progreso": posicion["progreso"],
                "origen_actual": posicion["origen"],
                "destino_actual": posicion["destino"],
                "id_arista_actual": posicion["id_arista"],
            }
        )
        convoy_estado["ruta_elegida"] = None
        if self._ultima_decision is not None:
            decision = self._ultima_decision
            ruta = decision.resultado
            convoy_estado["ruta_elegida"] = {
                "vertices": list(ruta.ruta),
                "aristas": [tramo.id_arista for tramo in ruta.tramos],
                "tiempo": ruta.tiempo,
                "costo": ruta.costo,
                "peligro": ruta.peligro,
                "motivo": decision.motivo,
                "explicacion": decision.explicacion,
            }

        traslados, reparaciones = [], []
        usos_helicoptero = 0
        motos_en_destino = {}
        llegaron_a_base = 0
        soldados_en_base = self.soldados_en_base
        if self.transporte is not None:
            traslados, reparaciones = self.transporte.estado(self.reloj.tiempo)
            usos_helicoptero = self.transporte.usos_restantes
            motos_en_destino = self.transporte.motos_en_destino.copy()
            llegaron_a_base = sum(
                soldado.id in self.transporte.soldados_trasladados for soldado in soldados_en_base
            )

        return EstadoPartida(
            tiempo=self.reloj.tiempo,
            convoy=convoy_estado,
            maquinas=[maquina.estado() for maquina in self.convoy.maquinas],
            torres=[torre.estado() for torre in self.torres],
            presupuesto=self.presupuesto.estado(),
            resultado=self._resultado,
            ultimos_eventos=deepcopy(self._eventos[-20:]),
            motivo_cierre=self._motivo_cierre,
            soldados_en_base=[soldado.estado() for soldado in soldados_en_base],
            puentes=self.rutas_ge.estado_puentes() if self.rutas_ge is not None else {},
            traslados=traslados,
            reparaciones=reparaciones,
            usos_helicoptero=usos_helicoptero,
            motos_en_destino=motos_en_destino,
            llegaron_a_base=llegaron_a_base,
        )
