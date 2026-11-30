from heapq import heappop, heappush
from math import isfinite


def dijkstra(inicio, vecinos_de):
    """
    Calcula distancias mínimas desde ``inicio``.

    ``vecinos_de`` debe ser una función que reciba un vértice y devuelva
    un diccionario ``{vecino: peso_no_negativo}``. El algoritmo no conoce
    el modelo de grafos, los puentes ni la interfaz: solo recibe pesos.

    Devuelve ``(distancias, anteriores)``.
    """
    distancias = {inicio: 0}
    anteriores = {inicio: None}
    cola = [(0, inicio)]
    finalizados = set()

    while cola:
        costo_actual, actual = heappop(cola)

        if actual in finalizados:
            continue
        finalizados.add(actual)

        for vecino, peso in vecinos_de(actual).items():
            if isinstance(peso, bool) or not isinstance(peso, (int, float)):
                raise ValueError("El peso de una arista debe ser numérico")
            if not isfinite(peso) or peso < 0:
                raise ValueError("Dijkstra requiere pesos finitos y no negativos")

            nuevo_costo = costo_actual + peso

            if nuevo_costo < distancias.get(vecino, float("inf")):
                distancias[vecino] = nuevo_costo
                anteriores[vecino] = actual
                heappush(cola, (nuevo_costo, vecino))

    return distancias, anteriores


def reconstruir_ruta(anteriores, inicio, fin):
    """Reconstruye la ruta desde ``inicio`` hasta ``fin``."""
    if fin not in anteriores:
        return []

    ruta = []
    visitados = set()
    actual = fin

    while actual is not None:
        if actual in visitados:
            return []
        visitados.add(actual)
        ruta.append(actual)
        actual = anteriores.get(actual)

    ruta.reverse()
    return ruta if ruta and ruta[0] == inicio else []
