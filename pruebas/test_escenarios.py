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
