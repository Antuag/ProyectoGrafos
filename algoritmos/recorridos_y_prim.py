def recorrido_anchura(grafo, inicio, medio=None):
    # Recorremos los vértices alcanzables por niveles desde inicio.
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
    # Usamos una pila para seguir una rama antes de explorar la siguiente.
    if not grafo.buscar_vertice(inicio):
        return []

    visitados = []
    pila = [inicio]

    while pila:
        actual = pila.pop()
        if actual not in visitados:
            visitados.append(actual)
            vecinos = list(grafo.obtener_vecinos(actual, medio))
            # El primero de la lista entra de último y sale primero de la pila.
            for i in range(len(vecinos) - 1, -1, -1):
                if vecinos[i] not in visitados:
                    pila.append(vecinos[i])

    return visitados


def Prim(grafo, inicio):
    if not grafo.buscar_vertice(inicio):
        return [], {}

    # Empezamos en la base. Llegar a ella desde ella misma cuesta 0.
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

            # En empate de tiempo, comparamos primero el ID de origen
            # y después el ID de destino.
            candidata = (tiempo, desde, hacia)

            if mejor_arista is None or candidata < mejor_arista:
                mejor_arista = candidata

    # Si no podemos agregar otro vértice a pie, terminamos.
    if mejor_arista is None:
        return

    tiempo, desde, hacia = mejor_arista
    arbol.append((desde, hacia, tiempo))
    visitados.append(hacia)
    distancia[hacia] = distancia[desde] + tiempo

    # Con el nuevo vértice incluido, buscamos la siguiente arista.
    _prim(grafo, visitados, arbol, distancia)