from math import isfinite


def numero_finito(valor):
    """True si ``valor`` es un número real finito (no bool)."""
    if isinstance(valor, bool):
        return False
    return isinstance(valor, (int, float)) and isfinite(valor)


def no_negativo(valor):
    """True si ``valor`` es un número finito mayor o igual a cero."""
    return numero_finito(valor) and valor >= 0


def positivo(valor):
    """True si ``valor`` es un número finito mayor que cero."""
    return numero_finito(valor) and valor > 0
