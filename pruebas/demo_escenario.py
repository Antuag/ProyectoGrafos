from argparse import ArgumentParser
from pathlib import Path

from modelo.cargador import cargar_escenario
from simulacion.escenario import crear_motor, planificar_escenario


ESCENARIO_PREDETERMINADO = (
    Path(__file__).resolve().parents[1] / "escenarios" / "corredor_ampliado.json"
)


def main():
    parser = ArgumentParser(description="Simula un escenario en consola sin dar órdenes.")
    parser.add_argument(
        "archivo", nargs="?", type=Path, default=ESCENARIO_PREDETERMINADO,
        help="Ruta del escenario JSON. Por defecto usa corredor_ampliado.json.",
    )
    args = parser.parse_args()
    try:
        escenario = cargar_escenario(args.archivo)
    except (ValueError, OSError) as error:
        parser.error(f"No se pudo cargar {args.archivo}: {error}")

    plan = planificar_escenario(escenario)
    motor = crear_motor(escenario, plan)
    while not motor.detenida:
        motor.ejecutar()
    final = motor.snapshot()

    print(f"Escenario: {args.archivo.name}")
    print(f"Árbol mínimo: {len(plan.aristas_arbol)} aristas")
    torres = ", ".join(torre.vertice for torre in plan.torres)
    print(f"Torres elegidas: {torres or 'Ninguna'}")
    print(f"Cobertura total: {plan.longitud_cubierta:g} unidades")
    ruta = escenario["ruta_inicial"]
    print(f"Ruta inicial ({ruta.tiempo:g} s): {' -> '.join(ruta.ruta)}")

    resultado = final.resultado or "Partida interrumpida"
    print(f"\nResultado: {resultado} en {final.tiempo:g} s")
    print(f"Motivo: {final.motivo_cierre}")
    print(f"Convoy: {final.convoy['maquinas_vivas']}/{final.convoy['maquinas_totales']} máquinas vivas")
    print(f"Saldo final: {final.presupuesto['disponible']:g}")

    print("\nÚltimos eventos:")
    for evento in final.ultimos_eventos[-8:]:
        print(f"  {evento['tiempo']:6.2f} s  {evento['detalle']}")


if __name__ == "__main__":
    main()
