from argparse import ArgumentParser

from algoritmos.recorridos_y_prim import Prim
from interfaz import TITULO_JUEGO
from interfaz.formato_ruta import (
    formatear_estado_puentes,
    formatear_resultado,
    formatear_rutas_por_medio,
)
from modelo.entidades import Defensor
from modelo.grafos import Grafo
from modelo.presupuesto import Presupuesto
from modelo.unidades import Convoy, Maquina, Soldado, Torre
from servicios.convoy import ServicioConvoy
from servicios.rutas import ServicioRutas
from simulacion.partida import MotorPartida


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


def demostrar_partida():
    gm = Grafo("GM")
    gm.agregar_vertice("E", 0, 0, "entrada")
    gm.agregar_vertice("I", 6, 0, "interseccion")
    gm.agregar_vertice("S", 6, 8, "salida")
    gm.agregar_corredor("C1", "E", "I", longitud=6, velocidad=2)
    gm.agregar_corredor("C2", "I", "S", longitud=20, velocidad=2)

    torre = Torre(
        "T1",
        "I",
        altura=2,
        capacidad=3,
        soldados=[Soldado.desde_tipo("A1", "artillero")],
    )
    convoy = Convoy(
        [
            Maquina.desde_tipo("M1", "tanque"),
            Maquina.desde_tipo("M2", "camion"),
        ],
        "E",
    )
    presupuesto = Presupuesto(1000)

    motor = MotorPartida(
        gm,
        convoy,
        torres=[torre],
        presupuesto=presupuesto,
    )
    motor.programar_compra("infanteria", 0.5)
    motor.correr()

    estado = motor.snapshot()
    print("Partida 30 nov - 3 dic")
    print(f"Tiempo final: {estado.tiempo:.2f} s")
    print(f"Resultado: {estado.resultado or 'Partida interrumpida'}")
    print(f"Motivo de cierre: {estado.motivo_cierre}")
    print(
        "Convoy: "
        f"{estado.convoy['vertice']} "
        f"({estado.convoy['x']:.2f}, {estado.convoy['y']:.2f}), "
        f"progreso={estado.convoy['progreso']}"
    )
    print("Máquinas:")
    for maquina in estado.maquinas:
        print(
            f"  {maquina['id']} ({maquina['tipo']}): "
            f"{maquina['hp_actual']:.0f}/{maquina['hp_maximo']:.0f} HP"
        )
    print("Presupuesto:")
    print(
        f"  disponible={estado.presupuesto['disponible']:.2f}, "
        f"gastado={estado.presupuesto['gastado']:.2f}, "
        f"reservado={estado.presupuesto['reservado']:.2f}"
    )
    print("Eventos:")
    for evento in estado.ultimos_eventos:
        print(
            f"  t={evento['tiempo']:.2f} {evento['tipo']}: "
            f"{evento['detalle']}"
        )


def main():
    parser = ArgumentParser(description=TITULO_JUEGO)
    parser.add_argument(
        "--demo", action="store_true", help="Ejecuta las demostraciones en consola."
    )
    args = parser.parse_args()
    if not args.demo:
        from interfaz.visor_mapas import abrir_visor

        abrir_visor()
        return

    demostrar_ge()
    print("\n" + "=" * 50 + "\n")
    demostrar_gm()
    print("\n" + "=" * 50 + "\n")
    demostrar_partida()


if __name__ == "__main__":
    main()
