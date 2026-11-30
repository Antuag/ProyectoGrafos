from typing import NamedTuple


class DatosSoldado(NamedTuple):
    """Valores de un tipo de soldado."""

    tipo: str
    costo: float
    dano: float
    alcance_base: float
    frecuencia: float


class DatosMaquina(NamedTuple):
    """Valores de un tipo de máquina enemiga."""

    tipo: str
    hp: float
    recompensa: float


# Valores provisionales. La lógica no los tiene incrustados: se cambian
# aquí cuando el enunciado fije la tabla definitiva.
SOLDADOS = {
    "infanteria": DatosSoldado(
        tipo="infanteria",
        costo=100.0,
        dano=10.0,
        alcance_base=5.0,
        frecuencia=1.0,
    ),
    "francotirador": DatosSoldado(
        tipo="francotirador",
        costo=300.0,
        dano=50.0,
        alcance_base=20.0,
        frecuencia=0.5,
    ),
    "artillero": DatosSoldado(
        tipo="artillero",
        costo=500.0,
        dano=100.0,
        alcance_base=15.0,
        frecuencia=0.2,
    ),
}

MAQUINAS = {
    "tanque": DatosMaquina(tipo="tanque", hp=200.0, recompensa=150.0),
    "camion": DatosMaquina(tipo="camion", hp=100.0, recompensa=100.0),
    "soldado_robot": DatosMaquina(tipo="soldado_robot", hp=50.0, recompensa=50.0),
}

# Ref = Rbase * (1 + beta * altura)
BETA_ALTURA = 0.1

# Límite de la partida en segundos.
LIMITE_TIEMPO = 300.0


def datos_soldado(tipo):
    """Devuelve los datos del tipo de soldado o lanza ValueError."""
    try:
        return SOLDADOS[tipo]
    except KeyError as error:
        raise ValueError(f"Tipo de soldado desconocido: {tipo}") from error


def datos_maquina(tipo):
    """Devuelve los datos del tipo de máquina o lanza ValueError."""
    try:
        return MAQUINAS[tipo]
    except KeyError as error:
        raise ValueError(f"Tipo de máquina desconocido: {tipo}") from error
