import unittest
from copy import deepcopy
from pathlib import Path

from modelo.cargador import cargar_escenario
from modelo.grafos import Grafo
from servicios.rutas import ServicioRutas
from servicios.torres import planificar_torres
from simulacion.escenario import crear_motor, planificar_escenario


ESCENARIO_COMPLEJO = Path(__file__).resolve().parents[1] / "escenarios" / "escenario_complejo.json"


class PruebaPlanificacionTorres(unittest.TestCase):
    def crear_mapas_ejemplo(self):
        # Small example from the technical video: the second choice changes
        # once the first tower covers corridors shared with other candidates.
        ge = Grafo("GE")
        ge.agregar_vertice("B", 1, 1, "base")
        ge.agregar_vertice("P1", 5, 5, "candidato", radio=3)
        ge.agregar_vertice("P2", 8, 5, "candidato", radio=3)
        ge.agregar_vertice("P3", 5, 10, "candidato", radio=2)
        # P4 watches every corridor but is not connected to the base.
        ge.agregar_vertice("P4", 9, 4, "candidato", radio=10)
        ge.agregar_arista("E1", "B", "P1", "camino", {"pie": 2})
        ge.agregar_arista("E2", "P1", "P2", "camino", {"pie": 2})
        ge.agregar_arista("E3", "B", "P3", "camino", {"pie": 6})

        gm = Grafo("GM")
        gm.agregar_vertice("V1", 5, 5, "entrada")
        gm.agregar_vertice("V2", 7, 5, "interseccion")
        gm.agregar_vertice("V3", 7, 3, "interseccion")
        gm.agregar_vertice("V4", 10, 5, "interseccion")
        gm.agregar_vertice("V5", 10, 7, "interseccion")
        gm.agregar_vertice("V6", 5, 10, "interseccion")
        gm.agregar_vertice("V7", 5, 12, "salida")
        gm.agregar_corredor("C1", "V1", "V2", longitud=10, velocidad=1)   # midpoint (6, 5)
        gm.agregar_corredor("C2", "V2", "V3", longitud=8, velocidad=1)    # midpoint (7, 4)
        gm.agregar_corredor("C3", "V4", "V5", longitud=4, velocidad=1)    # midpoint (10, 6)
        gm.agregar_corredor("C4", "V6", "V7", longitud=6, velocidad=1)    # midpoint (5, 11)
        return ge, gm

    def crear_mapas_empate(self, acceso_a, radio_a, acceso_b, radio_b, id_a="A", id_b="Z"):
        # Two candidates at the same place, each one reached by its own path.
        ge = Grafo("GE")
        ge.agregar_vertice("B", 1, 1, "base")
        ge.agregar_vertice(id_a, 5, 5, "candidato", radio=radio_a)
        ge.agregar_vertice(id_b, 5, 5.0001, "candidato", radio=radio_b)
        ge.agregar_arista("EA", "B", id_a, "camino", {"pie": acceso_a})
        ge.agregar_arista("EB", "B", id_b, "camino", {"pie": acceso_b})

        gm = Grafo("GM")
        gm.agregar_vertice("V1", 4, 5, "entrada")
        gm.agregar_vertice("V2", 6, 5, "interseccion")
        gm.agregar_vertice("V3", 8, 5, "salida")
        gm.agregar_corredor("Cerca", "V1", "V2", longitud=12, velocidad=1)   # midpoint (5, 5)
        gm.agregar_corredor("Lejos", "V2", "V3", longitud=4, velocidad=1)    # midpoint (7, 5)
        return ge, gm

    def test_la_segunda_torre_cambia_al_actualizar_la_cobertura(self):
        ge, gm = self.crear_mapas_ejemplo()
        plan = planificar_torres(ge, gm, "B", 3, 4)

        # Round 1: P1 = 18 / 1.5 = 12, P2 = 22 / 2 = 11, P3 = 6 / 2.5 = 2.4 -> P1
        # Round 2: P2 only adds C3: 4 / 2 = 2, P3 = 2.4                       -> P3
        # Round 3: P2 = 2                                                      -> P2
        self.assertEqual([torre.vertice for torre in plan.torres], ["P1", "P3", "P2"])
        self.assertEqual(plan.torres[0].puntuacion, 12)
        self.assertEqual(plan.torres[1].longitud_nueva, 6)
        self.assertEqual(plan.torres[2].corredores, ["C3"])
        self.assertEqual(plan.longitud_cubierta, 28)

    def test_un_candidato_fuera_de_la_componente_no_se_elige(self):
        ge, gm = self.crear_mapas_ejemplo()
        plan = planificar_torres(ge, gm, "B", 10, 4)
        self.assertNotIn("P4", [torre.vertice for torre in plan.torres])
        self.assertEqual(len(plan.arbol), 3)

    def test_se_detiene_en_K_y_cuando_nadie_aporta(self):
        ge, gm = self.crear_mapas_ejemplo()
        self.assertEqual(len(planificar_torres(ge, gm, "B", 1, 4).torres), 1)
        self.assertEqual(len(planificar_torres(ge, gm, "B", 10, 4).torres), 3)

    def test_empate_de_puntuacion_gana_el_de_menor_acceso(self):
        # A: 12 / (1 + 2 / 4) = 8. Z: 16 / (1 + 4 / 4) = 8. Same score, A is closer.
        ge, gm = self.crear_mapas_empate(acceso_a=2, radio_a=0.5, acceso_b=4, radio_b=2.1)
        plan = planificar_torres(ge, gm, "B", 1, 4)
        self.assertEqual(plan.torres[0].vertice, "A")
        self.assertEqual(plan.torres[0].puntuacion, 8)

    def test_empate_de_puntuacion_y_acceso_gana_el_menor_id(self):
        ge, gm = self.crear_mapas_empate(
            acceso_a=3, radio_a=0.5, acceso_b=3, radio_b=0.5, id_a="Beta", id_b="Alfa"
        )
        plan = planificar_torres(ge, gm, "B", 1, 4)
        self.assertEqual(plan.torres[0].vertice, "Alfa")


class PruebaEscenarioComplejo(unittest.TestCase):
    def setUp(self):
        self.escenario = cargar_escenario(ESCENARIO_COMPLEJO)

    def test_el_arbol_cubre_solo_la_componente_de_la_base(self):
        plan = planificar_escenario(self.escenario)
        # 11 positions, but "Nevado del Ruiz" has no connections: 10 vertices, 9 tree edges.
        self.assertEqual(len(plan.arbol), 9)
        self.assertNotIn("Nevado del Ruiz", [destino for _, destino, _ in plan.arbol])

    def test_el_acceso_sigue_el_arbol_y_no_el_camino_mas_corto(self):
        plan = planificar_escenario(self.escenario)
        # Ties at 4 s are broken by source ID, so Sur hangs from Los Yarumos in the
        # tree (13 + 3 = 16 s), although Base -> Cruce -> Sur takes only 7 s on foot.
        self.assertIn(("Los Yarumos", "Sur", 3), plan.arbol)
        rapido = ServicioRutas(self.escenario["ge"]).camino_minimo("Base", "Sur", "pie")
        self.assertEqual(rapido.tiempo, 7)

    def test_cobertura_superpuesta_cambia_la_segunda_torre(self):
        plan = planificar_escenario(self.escenario)
        # Round 1: Catedral 19 / 2.5 = 7.6 and Chipre 15 / 2 = 7.5 (second best).
        # Catedral covers C4 and C5, so Chipre drops to C3 only and Los Yarumos wins round 2.
        self.assertEqual(
            [torre.vertice for torre in plan.torres],
            ["Catedral", "Los Yarumos", "Recinto del Pensamiento", "Chipre"],
        )
        self.assertEqual(plan.torres[0].puntuacion, 7.6)
        self.assertEqual(plan.torres[3].corredores, ["C3"])
        self.assertEqual(plan.longitud_cubierta, 48)
        self.assertNotIn("Nevado del Ruiz", [torre.vertice for torre in plan.torres])

    def test_hay_ruta_alternativa_cuando_cae_P1(self):
        ge = deepcopy(self.escenario["ge"])
        antes = ServicioRutas(ge).camino_minimo("Base", "Chipre", "pie")
        self.assertEqual(antes.ruta, ["Base", "Cruce", "Chipre"])

        ge.finalizar_cruce_moto("P1")
        ge.finalizar_cruce_moto("P1")
        despues = ServicioRutas(ge).camino_minimo("Base", "Chipre", "pie")
        self.assertEqual(despues.ruta, ["Base", "Cruce", "Sur", "Los Yarumos", "Catedral", "Chipre"])
        self.assertEqual(despues.tiempo, 17)

    def test_vuelo_a_torre_casi_llena_reparte_sin_sobreocupar(self):
        motor = crear_motor(self.escenario)
        motor.iniciar()
        transporte = motor.transporte
        # Two ground trips reserve two of Catedral's three places.
        transporte.enviar_tierra("pie", "Base", "Catedral", ["S1"])
        transporte.enviar_tierra("pie", "Base", "Catedral", ["S2"])
        transporte.enviar_helicoptero("Base", "Catedral", ["S3", "S4", "S5", "S6"])
        motor.ejecutar(hasta=20)

        estado = motor.snapshot()
        torres = {torre["vertice"]: torre["soldados"] for torre in estado.torres}
        # Only S3 lands in Catedral; the rest go to Chipre, the closest tower with room.
        self.assertEqual(sorted(torres["Catedral"]), ["S1", "S2", "S3"])
        self.assertEqual(torres["Chipre"], ["S4", "S5", "S6"])
        for soldados in torres.values():
            self.assertLessEqual(len(soldados), 3)
        self.assertEqual(estado.presupuesto["gastado"], 150)
        self.assertEqual(estado.usos_helicoptero, 2)

    def test_la_partida_completa_corre_sin_errores(self):
        motor = crear_motor(self.escenario)
        motor.correr()
        estado = motor.snapshot()
        # Without soldiers in the towers the convoy reaches the exit.
        self.assertEqual(estado.resultado, "Derrota")
        self.assertEqual(estado.tiempo, 210)


if __name__ == "__main__":
    unittest.main()
