import io
import json
import unittest
from pathlib import Path
from unittest.mock import patch

from modelo.cargador import cargar_escenario
from simulacion.escenario import crear_motor, planificar_escenario


ESCENARIOS = Path(__file__).resolve().parents[1] / "escenarios"


class PruebaEscenarios(unittest.TestCase):
    def test_ambos_json_cargan_y_corren_hasta_la_salida(self):
        casos = (
            ("mapas_prueba.json", 90.0, 1, 2),
            ("operaciones.json", 240.0, 2, 1),
        )
        for archivo, segundos, torres, resistencia in casos:
            with self.subTest(archivo=archivo):
                escenario = cargar_escenario(ESCENARIOS / archivo)
                plan = planificar_escenario(escenario)
                motor = crear_motor(escenario, plan)
                motor.correr(hasta=0.5)
                inicial = motor.snapshot()
                self.assertEqual(inicial.tiempo, 0.5)
                self.assertEqual(inicial.convoy["ruta_elegida"]["tiempo"], segundos)
                self.assertEqual(len(inicial.torres), torres)

                motor.correr()
                final = motor.snapshot()
                self.assertEqual(final.resultado, "Derrota")
                self.assertEqual(final.tiempo, segundos)
                self.assertEqual(final.ultimos_eventos[-1]["tipo"], "FIN")

                nuevo = crear_motor(escenario, plan).snapshot()
                self.assertEqual(nuevo.tiempo, 0)
                self.assertEqual(nuevo.puentes["P1"].resistencia_actual, resistencia)

    def test_json_invalido_explica_el_problema(self):
        datos = json.loads((ESCENARIOS / "mapas_prueba.json").read_text(encoding="utf-8"))
        datos["convoy"]["tanque"] = -1
        casos = (
            ('{"GE":', "JSON inválido en línea"),
            (json.dumps(datos), "convoy.tanque debe ser un entero"),
        )
        for contenido, mensaje in casos:
            with self.subTest(mensaje=mensaje):
                with patch("builtins.open", return_value=io.StringIO(contenido)):
                    with self.assertRaisesRegex(ValueError, mensaje):
                        cargar_escenario("escenario.json")

    def test_archivo_invalido_para_demostracion(self):
        archivo = Path(__file__).resolve().parent / "datos" / "escenario_invalido.json"
        with self.assertRaisesRegex(ValueError, "falta 'tiempos'"):
            cargar_escenario(archivo)

    def test_defensor_cambia_la_ruta_al_llegar_al_paso(self):
        escenario = cargar_escenario(ESCENARIOS / "combate_y_desvio.json")
        casos = ((False, ["Directo"], 0), (True, ["Subida", "Bajada"], 1))
        for enviar, ruta, peligro_minimo in casos:
            with self.subTest(enviar=enviar):
                motor = crear_motor(escenario)
                motor.iniciar()
                self.assertEqual(motor.snapshot().convoy["ruta_elegida"]["aristas"],
                                 ["EntradaPaso", "Directo"])
                if enviar:
                    motor.transporte.enviar_tierra("pie", "Base", "Mirador", ["S1"])
                motor.ejecutar(hasta=20)
                decision = motor.snapshot().convoy["ruta_elegida"]
                self.assertEqual(decision["aristas"], ruta)
                self.assertGreaterEqual(decision["peligro"], peligro_minimo)

    def test_escenario_de_resistencia_con_convoy_vivo(self):
        motor = crear_motor(cargar_escenario(ESCENARIOS / "resistencia_300.json"))
        motor.correr()
        estado = motor.snapshot()
        self.assertEqual(estado.resultado, "Victoria por resistencia")
        self.assertEqual(estado.tiempo, 300)
        self.assertEqual(estado.convoy["maquinas_vivas"], 1)

    def test_escenario_de_desempate(self):
        escenario = cargar_escenario(ESCENARIOS / "desempate_300.json")
        casos = (
            (None, 300, "Derrota", ["LLEGADA", "FIN"]),
            (0, 6, "Victoria por eliminación", ["ATAQUE", "BAJA", "FIN"]),
            (294, 300, "Victoria por eliminación", ["ATAQUE", "BAJA", "FIN"]),
        )
        for enviar_en, tiempo_final, resultado, eventos_finales in casos:
            with self.subTest(enviar_en=enviar_en):
                motor = crear_motor(escenario)
                motor.iniciar()
                if enviar_en is not None:
                    motor.ejecutar(hasta=enviar_en)
                    motor.transporte.enviar_tierra("pie", "Base", "Mirador", ["S1"])
                motor.correr()
                estado = motor.snapshot()
                self.assertEqual((estado.tiempo, estado.resultado), (tiempo_final, resultado))
                tipos = [e["tipo"] for e in motor.eventos if e["tiempo"] == tiempo_final]
                self.assertEqual(tipos, eventos_finales)

    def test_corredor_ampliado_permite_rodeo_reparacion_y_vuelo(self):
        escenario = cargar_escenario(ESCENARIOS / "corredor_ampliado.json")
        plan = planificar_escenario(escenario)
        self.assertEqual(len(plan.aristas_arbol), 9)
        self.assertEqual({torre.vertice for torre in plan.torres}, {"Mirador", "Vigia", "Bastion"})
        self.assertEqual(escenario["ruta_inicial"].tiempo, 93)

        motor = crear_motor(escenario, plan)
        motor.iniciar()
        transporte = motor.transporte
        transporte.enviar_tierra("moto", "Base", "Mirador", ["S1", "S2"])
        motor.ejecutar(hasta=2)
        self.assertFalse(motor.snapshot().puentes["P1"].habilitada)
        rutas = motor.rutas_ge.rutas_por_medio("Base", "Mirador")
        self.assertFalse(rutas["moto"].hay_ruta)
        self.assertEqual(rutas["pie"].ruta, ["Base", "Paso Norte", "Mirador"])
        self.assertEqual(rutas["pie"].tiempo, 10)

        transporte.enviar_tierra("pie", "Base", "Mirador", ["S3"])
        transporte.reparar_puente("P1", "Base", ["S4", "S5"])
        motor.ejecutar(hasta=12)
        self.assertTrue(motor.snapshot().puentes["P1"].habilitada)
        transporte.enviar_helicoptero("Base", "Mirador", ["S4", "S5", "S6"])
        motor.ejecutar(hasta=25)
        estado = motor.snapshot()
        torres = {torre["vertice"]: torre["soldados"] for torre in estado.torres}
        self.assertEqual(torres["Bastion"], ["S4", "S5", "S6"])
        self.assertEqual(estado.convoy["destino_actual"], "Norte")
