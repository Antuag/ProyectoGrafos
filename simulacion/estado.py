from typing import NamedTuple, Optional


class EstadoPartida(NamedTuple):
    """
    Fotografía de la partida para que la interfaz dibuje.

    ``resultado`` queda en ``None`` en este corte: los finales se
    verifican en el siguiente. ``motivo_cierre`` explica por qué se
    detuvo el motor.
    """

    tiempo: float
    convoy: dict
    maquinas: list
    torres: list
    presupuesto: dict
    resultado: Optional[str]
    ultimos_eventos: list
    motivo_cierre: Optional[str] = None

    def a_diccionario(self):
        return self._asdict()
