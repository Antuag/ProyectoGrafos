from copy import deepcopy

from modelo.cargador import buscar_posicion_unica
from modelo.presupuesto import Presupuesto
from modelo.unidades import Convoy, Maquina, Soldado, Torre
from servicios.torres import planificar_torres
from simulacion.partida import MotorPartida


def planificar_escenario(escenario):
    ge = escenario["ge"]
    configuracion = escenario["configuracion"]
    return planificar_torres(
        ge, escenario["gm"], buscar_posicion_unica(ge, "base"),
        configuracion["max_torres"], configuracion["tiempo_referencia"],
    )


def crear_motor(escenario, plan=None):
    """Build a fresh match from a validated scenario."""
    if plan is None:
        plan = planificar_escenario(escenario)
    ge = deepcopy(escenario["ge"])
    gm = deepcopy(escenario["gm"])
    configuracion = escenario["configuracion"]
    entrada = buscar_posicion_unica(gm, "entrada")
    maquinas = []
    for tipo, cantidad in escenario["convoy"].items():
        for _ in range(cantidad):
            maquinas.append(Maquina.desde_tipo(f"M{len(maquinas) + 1}", tipo))
    soldados = []
    for tipo, cantidad in escenario["soldados_iniciales"].items():
        for _ in range(cantidad):
            soldados.append(Soldado.desde_tipo(f"S{len(soldados) + 1}", tipo))
    torres = []
    for seleccion in plan.torres:
        vertice = seleccion.vertice
        p = ge.posiciones[vertice]
        torres.append(Torre(vertice, vertice, altura=p["altura"], x=p["x"], y=p["y"]))
    return MotorPartida(
        gm,
        Convoy(maquinas, entrada),
        torres=torres,
        presupuesto=Presupuesto(configuracion["presupuesto_inicial"]),
        alpha=configuracion["alpha"],
        beta=configuracion["beta"],
        grafo_ge=ge,
        soldados_iniciales=soldados,
        helicoptero=configuracion["helicoptero"],
    )
