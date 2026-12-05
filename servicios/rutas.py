from typing import NamedTuple, Optional

from algoritmos.dijkstra import dijkstra, reconstruir_ruta
from modelo.peligro import peligro_corredor


class Tramo(NamedTuple):
    """Detalle de una arista recorrida por una ruta."""

    origen: str
    destino: str
    id_arista: str
    tipo: str
    tiempo: float
    peligro: float
    peso: float
    habilitada: bool
    resistencia_actual: Optional[int]
    resistencia_maxima: Optional[int]


class ResultadoRuta(NamedTuple):
    """Resultado de una búsqueda de camino."""

    costo: float
    tiempo: float
    peligro: float
    ruta: list[str]
    tramos: list[Tramo]

    @classmethod
    def invalida(cls):
        return cls(float("inf"), float("inf"), 0.0, [], [])

    @property
    def hay_ruta(self):
        return bool(self.ruta)


class EstadoPuente(NamedTuple):
    """Estado actual de un puente para mostrarlo en la interfaz."""

    id_arista: str
    origen: str
    destino: str
    habilitada: bool
    resistencia_actual: int
    resistencia_maxima: int


class ServicioRutas:
    """
    Servicio de rutas sobre GE y GM.

    Consume el núcleo ``algoritmos.dijkstra`` y se encarga de traducir
    el grafo, el medio de transporte, los puentes y el peligro a pesos.
    """

    def __init__(self, grafo, alpha=0.0, defensores=None):
        if alpha < 0:
            raise ValueError("alpha debe ser mayor o igual a cero")
        self.grafo = grafo
        self.alpha = alpha
        self.defensores = list(defensores or [])

    def _medio_por_defecto(self, medio):
        if medio is not None:
            return medio
        return "convoy" if self.grafo.red == "GM" else "pie"

    def _construir_pesos(self, medio, usar_peligro):
        """
        Construye los pesos de todas las aristas habilitadas que permiten
        el medio solicitado. Devuelve también el peligro de cada tramo.
        """
        pesos = {}
        peligros = {}

        for id_arista, conexion in self.grafo.conexiones.items():
            if not conexion["habilitada"]:
                continue
            if medio not in conexion["tiempos"]:
                continue

            tiempo = conexion["tiempos"][medio]
            peligro = 0.0
            if usar_peligro:
                peligro = peligro_corredor(
                    self.grafo, id_arista, self.defensores, medio
                )

            peso = tiempo + self.alpha * peligro
            origen = conexion["origen"]
            destino = conexion["destino"]

            pesos[(origen, destino)] = peso
            pesos[(destino, origen)] = peso
            peligros[(origen, destino)] = peligro
            peligros[(destino, origen)] = peligro

        return pesos, peligros

    def _vecinos(self, medio, pesos, evitar=None):
        """Adapta el grafo a la función que espera el núcleo de Dijkstra."""

        def vecinos(vertice):
            return {
                vecino: pesos[(vertice, vecino)]
                for vecino in self.grafo.obtener_vecinos(vertice, medio)
                if vecino != evitar and (vertice, vecino) in pesos
            }

        return vecinos

    def _crear_tramo(self, origen, destino, id_arista, conexion, medio, peligro):
        tiempo = conexion["tiempos"][medio]
        return Tramo(
            origen=origen,
            destino=destino,
            id_arista=id_arista,
            tipo=conexion["tipo"],
            tiempo=tiempo,
            peligro=peligro,
            peso=tiempo + self.alpha * peligro,
            habilitada=conexion["habilitada"],
            resistencia_actual=conexion.get("resistencia_actual"),
            resistencia_maxima=conexion.get("resistencia_maxima"),
        )

    def camino_minimo(self, inicio, fin, medio=None, usar_peligro=False, evitar=None):
        """
        Calcula la ruta de menor costo entre ``inicio`` y ``fin``.

        Si ``usar_peligro`` es True, usa w(e) = t(e) + alpha * P(e).
        """
        if (
            evitar in (inicio, fin)
            or not self.grafo.buscar_vertice(inicio)
            or not self.grafo.buscar_vertice(fin)
        ):
            return ResultadoRuta.invalida()

        medio = self._medio_por_defecto(medio)
        pesos, peligros = self._construir_pesos(medio, usar_peligro)
        distancias, anteriores = dijkstra(inicio, self._vecinos(medio, pesos, evitar))

        if fin not in distancias:
            return ResultadoRuta.invalida()

        ruta = reconstruir_ruta(anteriores, inicio, fin)
        if not ruta:
            return ResultadoRuta.invalida()

        tramos = []
        tiempo_total = 0.0
        peligro_total = 0.0

        for origen, destino in zip(ruta, ruta[1:]):
            id_arista = self.grafo.adyacencia[origen][destino]
            conexion = self.grafo.conexiones[id_arista]
            peligro = peligros.get((origen, destino), 0.0)
            tramo = self._crear_tramo(
                origen, destino, id_arista, conexion, medio, peligro
            )
            tramos.append(tramo)
            tiempo_total += tramo.tiempo
            peligro_total += tramo.peligro

        return ResultadoRuta(
            costo=distancias[fin],
            tiempo=tiempo_total,
            peligro=peligro_total,
            ruta=ruta,
            tramos=tramos,
        )

    def rutas_por_medio(self, inicio, fin, usar_peligro=False):
        """
        Calcula todas las rutas relevantes del grafo.

        En GE devuelve las rutas a pie y en moto. En GM devuelve la ruta
        del convoy.
        """
        medios = ("pie", "moto") if self.grafo.red == "GE" else ("convoy",)
        return {
            medio: self.camino_minimo(inicio, fin, medio, usar_peligro)
            for medio in medios
        }

    def tramo_directo(self, origen, destino, medio=None, usar_peligro=False):
        """Devuelve el tramo directo entre dos vértices, si existe."""
        if not self.grafo.buscar_vertice(origen) or not self.grafo.buscar_vertice(destino):
            return None

        id_arista = self.grafo.adyacencia.get(origen, {}).get(destino)
        if id_arista is None:
            return None

        conexion = self.grafo.conexiones[id_arista]
        medio = self._medio_por_defecto(medio)

        if not conexion["habilitada"] or medio not in conexion["tiempos"]:
            return None

        peligro = 0.0
        if usar_peligro:
            peligro = peligro_corredor(
                self.grafo, id_arista, self.defensores, medio
            )

        return self._crear_tramo(
            origen, destino, id_arista, conexion, medio, peligro
        )

    def estado_puentes(self):
        """Devuelve el estado actual de todos los puentes de GE."""
        estado = {}

        for id_arista, conexion in self.grafo.conexiones.items():
            if conexion["tipo"] != "puente":
                continue
            estado[id_arista] = EstadoPuente(
                id_arista=id_arista,
                origen=conexion["origen"],
                destino=conexion["destino"],
                habilitada=conexion["habilitada"],
                resistencia_actual=conexion["resistencia_actual"],
                resistencia_maxima=conexion["resistencia_maxima"],
            )

        return estado
