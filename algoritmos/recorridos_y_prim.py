def recorrido_anchura(grafo, inicio, medio=None):
    # Visit reachable vertices by level from the start.
    if not grafo.buscar_vertice(inicio):
        return []

    visitados = [inicio]
    cola = [inicio]

    while cola:
        actual = cola.pop(0)
        for vecino in grafo.obtener_vecinos(actual, medio):
            if vecino not in visitados:
                visitados.append(vecino)
                cola.append(vecino)

    return visitados


def recorrido_profundidad(grafo, inicio, medio=None):
    # Use a stack to follow one branch before exploring the next.
    if not grafo.buscar_vertice(inicio):
        return []

    visitados = []
    pila = [inicio]

    while pila:
        actual = pila.pop()
        if actual not in visitados:
            visitados.append(actual)
            vecinos = list(grafo.obtener_vecinos(actual, medio))
            # Push neighbors in reverse so the first neighbor comes off the stack first.
            for i in range(len(vecinos) - 1, -1, -1):
                if vecinos[i] not in visitados:
                    pila.append(vecinos[i])

    return visitados


def Prim(grafo, inicio):
    if not grafo.buscar_vertice(inicio):
        return [], {}

    # The base has access time zero.
    visitados = [inicio]
    arbol = []
    distancia = {inicio: 0}

    _prim(grafo, visitados, arbol, distancia)
    return arbol, distancia


def _prim(grafo, visitados, arbol, distancia):
    mejor_arista = None

    for desde in visitados:
        vecinos = grafo.obtener_vecinos(desde, "pie")

        for hacia, tiempo in vecinos.items():
            if hacia in visitados:
                continue

            # For equal times, compare the source ID first
            # and then the destination ID.
            candidata = (tiempo, desde, hacia)

            if mejor_arista is None or candidata < mejor_arista:
                mejor_arista = candidata

    # Stop when no other vertex can be reached on foot.
    if mejor_arista is None:
        return

    tiempo, desde, hacia = mejor_arista
    arbol.append((desde, hacia, tiempo))
    visitados.append(hacia)
    distancia[hacia] = distancia[desde] + tiempo

    # Search for the next edge after adding the vertex.
    _prim(grafo, visitados, arbol, distancia)