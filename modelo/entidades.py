from typing import NamedTuple


class Defensor(NamedTuple):
    """
    Datos mínimos para estimar el peligro de un punto.

    ``alcance_efectivo`` ya incluye el alcance base del soldado y la
    altura de la torre: Rbase * (1 + beta * z).
    """

    x: float
    y: float
    dano: float
    frecuencia: float
    alcance_efectivo: float
