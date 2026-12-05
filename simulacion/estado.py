from typing import NamedTuple, Optional


class EstadoPartida(NamedTuple):
    """
    Fotografía de la partida para que la interfaz dibuje.

    ``resultado`` is set on a victory or defeat.
    ``motivo_cierre`` also describes stops caused by invalid scenarios.
    """

    tiempo: float
    convoy: dict
    maquinas: list
    torres: list
    presupuesto: dict
    resultado: Optional[str]
    ultimos_eventos: list
    motivo_cierre: Optional[str]
    soldados_en_base: list
    puentes: dict
    traslados: list
    reparaciones: list
    usos_helicoptero: int
    motos_en_destino: dict
    llegaron_a_base: int

    def a_diccionario(self):
        return self._asdict()
