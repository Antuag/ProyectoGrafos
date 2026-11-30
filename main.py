from algoritmos.recorridos_y_prim import Prim
from interfaz.formato_ruta import (
    formatear_estado_puentes,
    formatear_resultado,
    formatear_rutas_por_medio,
)
from modelo.entidades import Defensor
from modelo.grafos import Grafo
from servicios.convoy import ServicioConvoy
from servicios.rutas import ServicioRutas


def demostrar_ge():
    ge = Grafo("GE")
    ge.agregar_vertice("B", 1, 1, "base")
    ge.agregar_vertice("A", 3, 1, "transito")
    ge.agregar_arista(
        "P1",
        "B",
        "A",
        "puente",
        {"pie": 5, "moto": 2},
        resistencia_maxima=2,
    )

    arbol, distancia = Prim(ge, "B")
    print("Árbol de expansión mínima:", arbol)
    print("Distancias desde B:", distancia)
    print()

    servicio = ServicioRutas(ge)
    print(formatear_rutas_por_medio(servicio.rutas_por_medio("B", "A")))
    print()
    print("Estado de puentes:")
    print(formatear_estado_puentes(servicio.estado_puentes()))
    print()

    ge.finalizar_cruce_moto("P1")
    ge.finalizar_cruce_moto("P1")
    print("Después de destruir P1:")
    print(formatear_rutas_por_medio(servicio.rutas_por_medio("B", "A")))
    print()

    ge.finalizar_reparacion("P1")
    print("Después de reparar P1:")
    print(formatear_rutas_por_medio(servicio.rutas_por_medio("B", "A")))


def demostrar_gm():
    gm = Grafo("GM")
    gm.agregar_vertice("E", 0, 0, "entrada")
    gm.agregar_vertice("I", 6, 0, "interseccion")
    gm.agregar_vertice("S", 6, 8, "salida")
    gm.agregar_corredor("C1", "E", "I", longitud=6, velocidad=2)
    gm.agregar_corredor("C2", "I", "S", longitud=8, velocidad=2)
    gm.agregar_corredor("C3", "E", "S", longitud=10, velocidad=1)

    servicio = ServicioRutas(gm)
    print(
        formatear_resultado(
            servicio.camino_minimo("E", "S"),
            "Ruta inicial del laberinto",
        )
    )
    print()

    defensores = [Defensor(3, 0, 10, 1, 1)]
    servicio_peligro = ServicioRutas(gm, alpha=0.5, defensores=defensores)
    print(
        formatear_resultado(
            servicio_peligro.camino_minimo("E", "I", usar_peligro=True),
            "Evaluación del corredor E -> I con peligro",
        )
    )
    print()
    print(
        formatear_resultado(
            servicio_peligro.camino_minimo("E", "S", usar_peligro=True),
            "Ruta del convoy con peligro",
        )
    )
    print()

    convoy = ServicioConvoy(servicio_peligro, salida="S", usar_peligro=True)
    historial, tiempo = convoy.simular("E")
    print(f"Simulación del convoy: {tiempo:.2f} s")
    for vertice, decision in historial:
        print(
            f"  {vertice}: siguiente={decision.siguiente} "
            f"({decision.motivo})"
        )


if __name__ == "__main__":
    demostrar_ge()
    print("\n" + "=" * 50 + "\n")
    demostrar_gm()
