from heapq import heappop, heappush
from typing import NamedTuple, Optional

from modelo.numeros import numero_finito

# Prioridades de este corte. Un número menor se procesa primero cuando dos
# eventos ocurren en el mismo instante.
PRIORIDAD_ATAQUE = 0
PRIORIDAD_LLEGADA = 1
PRIORIDAD_SALIDA = 2
PRIORIDAD_COMPRA = 3
PRIORIDAD_TIEMPO = 4
PRIORIDAD_EXTERNO = 5


class Evento(NamedTuple):
    """Evento programado en la cola."""

    tiempo: float
    prioridad: int
    secuencia: int
    tipo: str
    datos: Optional[dict]


class ColaEventos:
    """
    Cola de prioridad ordenada por tiempo.

    El orden es ``(tiempo, prioridad, secuencia)``. La secuencia es única
    y garantiza un desempate determinista aunque el tiempo y la prioridad
    coincidan.
    """

    def __init__(self, tiempo_inicial=0.0):
        if not numero_finito(tiempo_inicial) or tiempo_inicial < 0:
            raise ValueError("El tiempo inicial debe ser un número finito no negativo")
        self._cola = []
        self._secuencia = 0
        self._ahora = float(tiempo_inicial)

    @property
    def ahora(self):
        return self._ahora

    def programar(
        self,
        tiempo,
        tipo,
        datos=None,
        prioridad=PRIORIDAD_EXTERNO,
        tiempo_actual=None,
    ):
        """
        Programa un evento y devuelve el ``Evento`` creado.

        ``tiempo_actual`` permite rechazar eventos que ya quedaron en el
        pasado. Si se omite, se usa el último tiempo conocido por la cola.
        """
        if not numero_finito(tiempo) or tiempo < 0:
            raise ValueError("El tiempo del evento debe ser finito y no negativo")
        if not isinstance(tipo, str) or not tipo.strip():
            raise ValueError("El tipo de evento debe ser texto no vacío")
        if isinstance(prioridad, bool) or not isinstance(prioridad, int):
            raise ValueError("La prioridad debe ser un entero")
        if tiempo_actual is not None:
            if not numero_finito(tiempo_actual) or tiempo_actual < 0:
                raise ValueError("El tiempo actual debe ser finito y no negativo")
            referencia = max(self._ahora, float(tiempo_actual))
        else:
            referencia = self._ahora

        if tiempo < referencia - 1e-9:
            raise ValueError("No se pueden programar eventos en el pasado")

        self._ahora = referencia
        self._secuencia += 1
        evento = Evento(
            tiempo=float(tiempo),
            prioridad=prioridad,
            secuencia=self._secuencia,
            tipo=tipo,
            datos=datos,
        )
        heappush(self._cola, evento)
        return evento

    def cima(self):
        """Devuelve el próximo evento sin sacarlo de la cola."""
        if not self._cola:
            return None
        return self._cola[0]

    def siguiente(self):
        """Saca y devuelve el próximo evento, o ``None`` si está vacía."""
        if not self._cola:
            return None
        evento = heappop(self._cola)
        self._ahora = max(self._ahora, evento.tiempo)
        return evento

    def vacia(self):
        return not self._cola

    def __len__(self):
        return len(self._cola)
