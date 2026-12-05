from typing import NamedTuple, Optional

from servicios.rutas import ResultadoRuta


class Decision(NamedTuple):
    """
    Decisión del convoy en un vértice.

    ``retrocede`` es True cuando se aplicó la regla de retroceso: se
    encontró una primera salida alternativa o se permitió volver al
    vértice anterior.
    """

    siguiente: Optional[str]
    resultado: ResultadoRuta
    retrocede: bool
    motivo: str

    @property
    def explicacion(self):
        """Describe why the next corridor was chosen."""
        motivos = {
            "ruta normal": "Se eligió la ruta de menor costo hacia la salida.",
            "primera salida alternativa": "Se eligió otra ruta para evitar el retroceso inmediato.",
            "retroceso permitido": "Se permite retroceder porque no hay otra ruta hacia la salida.",
        }
        return motivos.get(self.motivo, self.motivo)


class ServicioConvoy:
    """
    Navegación reactiva del convoy.

    En cada vértice recalcula la ruta hasta la salida y devuelve solo el
    primer corredor. Si la ruta implica volver al vértice anterior, busca
    una primera salida alternativa antes de permitir el retroceso.
    """

    def __init__(self, servicio_rutas, salida, usar_peligro=True):
        self.rutas = servicio_rutas
        self.salida = salida
        self.usar_peligro = usar_peligro

    def decidir(self, actual, anterior):
        """Decide el siguiente corredor desde ``actual``."""
        resultado = self.rutas.camino_minimo(
            actual, self.salida, "convoy", self.usar_peligro
        )

        if not resultado.ruta:
            return Decision(None, resultado, False, "sin ruta")

        if len(resultado.ruta) == 1:
            return Decision(None, resultado, False, "en la salida")

        primero = resultado.ruta[1]

        if primero != anterior:
            return Decision(primero, resultado, False, "ruta normal")

        alternativas = []

        for vecino in self.rutas.grafo.obtener_vecinos(actual, "convoy"):
            if vecino == anterior:
                continue

            tramo = self.rutas.tramo_directo(
                actual, vecino, "convoy", self.usar_peligro
            )
            if tramo is None:
                continue

            subruta = self.rutas.camino_minimo(
                vecino, self.salida, "convoy", self.usar_peligro, evitar=actual
            )
            if not subruta.ruta:
                continue

            costo_total = tramo.peso + subruta.costo
            alternativas.append((costo_total, vecino, tramo, subruta))

        if not alternativas:
            return Decision(anterior, resultado, True, "retroceso permitido")

        alternativas.sort(key=lambda alternativa: (alternativa[0], alternativa[1]))
        costo, vecino, tramo, subruta = alternativas[0]

        ruta_alternativa = [actual] + subruta.ruta
        tramos_alternativos = [tramo] + subruta.tramos
        resultado_alternativo = ResultadoRuta(
            costo=costo,
            tiempo=tramo.tiempo + subruta.tiempo,
            peligro=tramo.peligro + subruta.peligro,
            ruta=ruta_alternativa,
            tramos=tramos_alternativos,
        )

        return Decision(
            vecino,
            resultado_alternativo,
            True,
            "primera salida alternativa",
        )

    def avanzar(self, actual, anterior):
        """
        Avanza un corredor completo.

        Devuelve (nuevo_actual, nuevo_anterior, decision, tiempo_del_tramo).
        """
        decision = self.decidir(actual, anterior)

        if decision.siguiente is None:
            return actual, anterior, decision, 0.0

        tiempo = decision.resultado.tramos[0].tiempo
        return decision.siguiente, actual, decision, tiempo

    def simular(self, entrada, anterior=None, max_pasos=100):
        """
        Recorre el laberinto recalculando la ruta en cada vértice.

        Devuelve (historial, tiempo_total). El historial contiene pares
        (vértice_actual, decision). Se detiene al llegar a la salida o al
        quedarse sin ruta.
        """
        actual = entrada
        tiempo_total = 0.0
        historial = []

        for _ in range(max_pasos):
            decision = self.decidir(actual, anterior)
            historial.append((actual, decision))

            if decision.siguiente is None:
                break

            tiempo_total += decision.resultado.tramos[0].tiempo
            anterior, actual = actual, decision.siguiente

        return historial, tiempo_total
