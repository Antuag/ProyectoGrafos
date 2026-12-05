from math import hypot
from typing import NamedTuple

from algoritmos.recorridos_y_prim import Prim
from modelo.peligro import punto_medio


class SeleccionTorre(NamedTuple):
    vertice: str
    corredores: list
    longitud_nueva: float
    acceso: float
    puntuacion: float


class PlanTorres(NamedTuple):
    arbol: list
    aristas_arbol: list
    torres: list
    corredores_cubiertos: set
    longitud_cubierta: float


def planificar_torres(ge, gm, base, max_torres, tiempo_referencia):
    """Choose reachable towers by new coverage and access time on the tree."""
    arbol, tiempos = Prim(ge, base)
    aristas_arbol = [ge.adyacencia[origen][destino] for origen, destino, _ in arbol]
    puntos_medios = {id_c: punto_medio(gm, id_c) for id_c in gm.conexiones}
    vigilancia = {}
    for vertice, datos in ge.posiciones.items():
        if datos["tipo"] == "candidato" and vertice in tiempos:
            vigilancia[vertice] = [
                id_c for id_c, (x, y) in puntos_medios.items()
                if hypot(datos["x"] - x, datos["y"] - y) <= datos["radio"]
            ]

    torres = []
    cubiertos = set()
    longitud_total = 0
    while len(torres) < max_torres:
        mejor = None
        for vertice, corredores in vigilancia.items():
            nuevos = [id_c for id_c in corredores if id_c not in cubiertos]
            longitud = sum(gm.conexiones[id_c]["longitud"] for id_c in nuevos)
            if longitud == 0:
                continue
            acceso = tiempos[vertice]
            puntuacion = longitud / (1 + acceso / tiempo_referencia)
            if mejor is None or (-puntuacion, acceso, vertice) < (
                -mejor.puntuacion, mejor.acceso, mejor.vertice
            ):
                mejor = SeleccionTorre(vertice, nuevos, longitud, acceso, puntuacion)
        if mejor is None:
            break
        torres.append(mejor)
        cubiertos.update(mejor.corredores)
        longitud_total += mejor.longitud_nueva
        del vigilancia[mejor.vertice]
    return PlanTorres(arbol, aristas_arbol, torres, cubiertos, longitud_total)
