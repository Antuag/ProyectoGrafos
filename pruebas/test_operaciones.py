import unittest
from pathlib import Path

from modelo.cargador import cargar_escenario
from simulacion.escenario import crear_motor, planificar_escenario


ESCENARIO = Path(__file__).resolve().parents[1] / "escenarios" / "operaciones.json"


class PruebaOperaciones(unittest.TestCase):
    def setUp(self):
        self.escenario = cargar_escenario(ESCENARIO)

    def crear_partida(self):
        motor = crear_motor(self.escenario)
        motor.iniciar()
        return motor

    def test_prim_y_cobertura_elegida(self):
        ge = self.escenario["ge"]
        ge.agregar_vertice("Aislada", 2, 2, "candidato", radio=100)
        plan = planificar_escenario(self.escenario)

        self.assertEqual([torre.vertice for torre in plan.torres], ["Mirador", "Vigia"])
        self.assertEqual(plan.corredores_cubiertos, {"C1", "C2", "C3"})
        self.assertEqual(plan.longitud_cubierta, 21)
        self.assertEqual(set(plan.aristas_arbol), {"P1", "CaminoSur", "Loma"})

    def test_compra_y_reserva_terrestre(self):
        motor = self.crear_partida()
        soldado = motor.comprar_soldado("infanteria")
        transporte = motor.transporte
        transporte.enviar_tierra("pie", "Base", "Mirador", [soldado.id])
        inicio = motor.snapshot()
        self.assertEqual(inicio.presupuesto["disponible"], 900)
        self.assertEqual(inicio.torres[0]["reservados"], 1)
        self.assertNotIn(soldado, motor.soldados_en_base)
        with self.assertRaises(ValueError):
            transporte.enviar_tierra("moto", "Base", "Mirador", [soldado.id, "S1"])
        self.assertEqual(motor.snapshot(), inicio)

        motor.ejecutar(hasta=3)
        self.assertEqual(soldado.torre.vertice, "Mirador")
        self.assertEqual(motor.snapshot().torres[0]["reservados"], 0)

    def test_previsualizar_ordenes_no_consume_recursos(self):
        motor = self.crear_partida()
        transporte = motor.transporte
        inicial = motor.snapshot()
        eventos = motor.eventos

        _, _, ruta = transporte.preparar_tierra("moto", "Base", "Mirador", ["S1", "S2"])
        self.assertEqual(ruta.tiempo, 1)
        _, costo, _ = transporte.preparar_vuelo("Base", "Mirador", ["S1"])
        self.assertEqual(costo, 200)
        self.assertEqual(motor.snapshot(), inicial)
        self.assertEqual(motor.eventos, eventos)

        transporte.enviar_tierra("moto", "Base", "Mirador", ["S1", "S2"])
        motor.ejecutar(hasta=1)
        puente_caido = motor.snapshot()
        eventos = motor.eventos

        with self.assertRaisesRegex(ValueError, r"P1.*a pie \(5 s\)"):
            transporte.preparar_tierra("moto", "Base", "Mirador", ["S3"])
        _, reglas = transporte.preparar_reparacion("P1", "Base", ["S3", "S4"])
        self.assertEqual(reglas["duracion"], 5)
        self.assertEqual(motor.snapshot(), puente_caido)
        self.assertEqual(motor.eventos, eventos)

    def test_colapso_permite_terminar_el_cruce_y_cambia_las_rutas_nuevas(self):
        motor = self.crear_partida()
        transporte = motor.transporte
        transporte.enviar_tierra("pie", "Base", "Mirador", ["S1"])
        transporte.enviar_tierra("moto", "Base", "Mirador", ["S2", "S3"])
        motor.ejecutar(hasta=1)
        self.assertFalse(motor.snapshot().puentes["P1"].habilitada)
        self.assertEqual(motor.snapshot().torres[0]["ocupados"], 2)
        self.assertEqual(motor.rutas_ge.camino_minimo("Base", "Mirador", "pie").ruta,
                         ["Base", "Cruce", "Mirador"])

        motor.ejecutar(hasta=3)
        self.assertEqual(motor.snapshot().torres[0]["ocupados"], 3)
        self.assertTrue(self.escenario["ge"].conexiones["P1"]["habilitada"])

    def test_reparacion_reanuda_a_quien_esperaba(self):
        motor = self.crear_partida()
        transporte = motor.transporte
        transporte.enviar_helicoptero("Base", "Vigia", ["S1"])
        motor.ejecutar(hasta=2)
        transporte.enviar_tierra("moto", "Vigia", "Base", ["S1"])
        transporte.enviar_tierra("moto", "Base", "Mirador", ["S2", "S3"])
        motor.ejecutar(hasta=4)
        self.assertTrue(motor.snapshot().traslados[0]["espera"])

        transporte.reparar_puente("P1", "Base", ["S4", "S5"])
        self.assertEqual(motor.snapshot().reparaciones[0]["restante"], 5)
        self.assertEqual([s.id for s in motor.soldados_en_base], ["S6"])
        motor.ejecutar(hasta=9)
        estado = motor.snapshot()
        self.assertFalse(estado.reparaciones)
        self.assertTrue(estado.puentes["P1"].habilitada)
        self.assertFalse(estado.traslados[0]["espera"])
        motor.ejecutar(hasta=10)
        self.assertIn("S1", [s.id for s in motor.soldados_en_base])

    def test_vuelo_reparte_sin_ocupar_la_plaza_reservada_por_tierra(self):
        motor = self.crear_partida()
        transporte = motor.transporte
        transporte.enviar_tierra("pie", "Base", "Mirador", ["S1"])
        transporte.enviar_helicoptero("Base", "Mirador", ["S2", "S3", "S4", "S5"])
        motor.ejecutar(hasta=4)

        estado = motor.snapshot()
        self.assertEqual(estado.torres[0]["soldados"], ["S2", "S3", "S1"])
        self.assertEqual(estado.torres[1]["soldados"], ["S4", "S5"])
        self.assertEqual(estado.presupuesto["gastado"], 200)
        self.assertEqual(estado.usos_helicoptero, 1)

    def test_vuelo_devuelve_excedentes_a_la_base(self):
        self.escenario["configuracion"]["max_torres"] = 1
        motor = self.crear_partida()
        motor.transporte.enviar_helicoptero("Base", "Mirador", ["S1", "S2", "S3", "S4"])
        motor.ejecutar(hasta=4)

        estado = motor.snapshot()
        self.assertEqual(estado.torres[0]["soldados"], ["S1", "S2", "S3"])
        self.assertIn("S4", [s.id for s in motor.soldados_en_base])
        self.assertEqual(estado.presupuesto["gastado"], 200)
        self.assertEqual(estado.usos_helicoptero, 1)
