from math import hypot

from modelo.numeros import no_negativo


def posicion_torre(grafo, torre):
    """Devuelve las coordenadas de la torre."""
    if torre.x is not None and torre.y is not None:
        return torre.x, torre.y
    if grafo is None or torre.vertice not in grafo.posiciones:
        raise ValueError(f"La torre {torre.id} no tiene posición conocida")
    datos = grafo.posiciones[torre.vertice]
    return datos["x"], datos["y"]


def alcance_efectivo(soldado, torre, beta=0.0):
    """
    Calcula Ref = Rbase * (1 + beta * altura).

    ``beta`` debe ser no negativo.
    """
    if not no_negativo(beta):
        raise ValueError("beta debe ser finito y no negativo")
    return soldado.alcance_base * (1.0 + float(beta) * torre.altura)


def enemigos_en_alcance(convoy, grafo, torre, alcance, tiempo):
    """
    Devuelve las máquinas vivas que están dentro del alcance.

    Como todas las vivas comparten posición, o entran todas o no entra
    ninguna.
    """
    if not no_negativo(alcance):
        raise ValueError("El alcance debe ser finito y no negativo")

    posicion = convoy.posicion_en(tiempo, grafo)
    x_torre, y_torre = posicion_torre(grafo, torre)
    distancia = hypot(posicion["x"] - x_torre, posicion["y"] - y_torre)

    if distancia <= alcance + 1e-9:
        return convoy.vivos()
    return []


def seleccionar_objetivo(enemigos):
    """
    Elige la máquina viva con menor HP actual.

    El desempate es por ID para que el resultado sea determinista.
    """
    vivos = [enemigo for enemigo in enemigos if enemigo.viva]
    if not vivos:
        return None
    return min(vivos, key=lambda maquina: (maquina.hp_actual, maquina.id))


def aplicar_ataque(soldado, torre, convoy, grafo, tiempo, beta=0.0):
    """
    Aplica un ataque y devuelve la lista de máquinas que murieron.

    Infantería y francotirador atacan a una sola máquina. El artillero
    daña a todas las vivas dentro de su alcance.
    """
    alcance = alcance_efectivo(soldado, torre, beta)
    enemigos = enemigos_en_alcance(convoy, grafo, torre, alcance, tiempo)
    if not enemigos:
        return []

    if soldado.tipo == "artillero":
        objetivos = enemigos
    else:
        objetivo = seleccionar_objetivo(enemigos)
        objetivos = [] if objetivo is None else [objetivo]

    eliminadas = []
    for maquina in objetivos:
        if maquina.recibir_dano(soldado.dano):
            eliminadas.append(maquina)
    return eliminadas
