from math import hypot


def _obtener_conexion(grafo, id_arista):
    conexion = grafo.conexiones.get(id_arista)
    if conexion is None:
        raise ValueError(f"No existe la arista {id_arista}")
    return conexion


def posicion_corredor(grafo, id_arista):
    """Devuelve las coordenadas de los extremos de una arista."""
    conexion = _obtener_conexion(grafo, id_arista)
    origen = grafo.posiciones[conexion["origen"]]
    destino = grafo.posiciones[conexion["destino"]]
    return (origen["x"], origen["y"]), (destino["x"], destino["y"])


def punto_medio(grafo, id_arista):
    """Devuelve el punto medio horizontal de una arista."""
    (x_origen, y_origen), (x_destino, y_destino) = posicion_corredor(
        grafo, id_arista
    )
    return ((x_origen + x_destino) / 2, (y_origen + y_destino) / 2)


def distancia(punto_a, punto_b):
    """Distancia euclidiana horizontal entre dos puntos."""
    return hypot(punto_a[0] - punto_b[0], punto_a[1] - punto_b[1])


def tasa_danio(punto, defensores):
    """
    Calcula D(q) = suma de dano * frecuencia de los defensores que
    alcanzan el punto. En esta estimación cada soldado cuenta una vez.
    """
    total = 0.0

    for defensor in defensores:
        if distancia(punto, (defensor.x, defensor.y)) <= defensor.alcance_efectivo:
            total += defensor.dano * defensor.frecuencia

    return total


def peligro_corredor(grafo, id_arista, defensores, medio="convoy"):
    """
    Evalúa el peligro en inicio, punto medio y final de una arista.

    Devuelve P(e) = promedio de las tres tasas * tiempo de recorrido.
    """
    conexion = _obtener_conexion(grafo, id_arista)

    if medio not in conexion["tiempos"]:
        return 0.0

    inicio, final = posicion_corredor(grafo, id_arista)
    centro = ((inicio[0] + final[0]) / 2, (inicio[1] + final[1]) / 2)
    tasas = [tasa_danio(punto, defensores) for punto in (inicio, centro, final)]
    promedio = sum(tasas) / 3.0

    return promedio * conexion["tiempos"][medio]


def peso_corredor(grafo, id_arista, defensores, alpha=0.0, medio="convoy"):
    """
    Calcula w(e) = t(e) + alpha * P(e).

    Devuelve ``None`` si la arista no permite el medio solicitado.
    """
    if alpha < 0:
        raise ValueError("alpha debe ser mayor o igual a cero")

    conexion = _obtener_conexion(grafo, id_arista)
    if medio not in conexion["tiempos"]:
        return None

    tiempo = conexion["tiempos"][medio]
    return tiempo + alpha * peligro_corredor(
        grafo, id_arista, defensores, medio
    )
