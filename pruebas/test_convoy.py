import unittest

from modelo.grafos import Grafo
from servicios.convoy import ServicioConvoy
from servicios.rutas import ServicioRutas


class PruebaServicioConvoy(unittest.TestCase):
    def crear_grafo_con_alternativa(self):
        gm = Grafo("GM")
        gm.agregar_vertice("E", 0, 0, "entrada")
        gm.agregar_vertice("I", 6, 0, "interseccion")
        gm.agregar_vertice("S", 6, 8, "salida")
        gm.agregar_corredor("EI", "E", "I", longitud=6, velocidad=2)
        gm.agregar_corredor("ES", "E", "S", longitud=1, velocidad=1)
        gm.agregar_corredor("IS", "I", "S", longitud=5, velocidad=1)
        return gm

    def crear_grafo_sin_alternativa(self):
        gm = Grafo("GM")
        gm.agregar_vertice("E", 0, 0, "entrada")
        gm.agregar_vertice("I", 6, 0, "interseccion")
        gm.agregar_vertice("S", 6, 8, "salida")
        gm.agregar_corredor("EI", "E", "I", longitud=6, velocidad=2)
        gm.agregar_corredor("ES", "E", "S", longitud=1, velocidad=1)
        return gm

    def test_ruta_normal_no_retrocede(self):
        servicio = ServicioConvoy(
            ServicioRutas(self.crear_grafo_con_alternativa()),
            salida="S",
            usar_peligro=False,
        )

        decision = servicio.decidir("E", None)

        self.assertEqual(decision.siguiente, "S")
        self.assertFalse(decision.retrocede)
        self.assertEqual(decision.motivo, "ruta normal")

    def test_busca_primera_salida_alternativa(self):
        servicio = ServicioConvoy(
            ServicioRutas(self.crear_grafo_con_alternativa()),
            salida="S",
            usar_peligro=False,
        )

        decision = servicio.decidir("I", "E")

        self.assertEqual(decision.siguiente, "S")
        self.assertTrue(decision.retrocede)
        self.assertEqual(decision.motivo, "primera salida alternativa")
        self.assertEqual(decision.resultado.ruta, ["I", "S"])
        self.assertEqual(decision.resultado.tiempo, 5.0)

    def test_sin_alternativa_permite_retroceso(self):
        servicio = ServicioConvoy(
            ServicioRutas(self.crear_grafo_sin_alternativa()),
            salida="S",
            usar_peligro=False,
        )

        decision = servicio.decidir("I", "E")

        self.assertEqual(decision.siguiente, "E")
        self.assertTrue(decision.retrocede)
        self.assertEqual(decision.motivo, "retroceso permitido")
        self.assertEqual(decision.resultado.ruta, ["I", "E", "S"])

    def test_callejon_sin_salida_no_cuenta_como_alternativa(self):
        gm = self.crear_grafo_sin_alternativa()
        gm.agregar_vertice("R", 7, 0, "interseccion")
        gm.agregar_corredor("IR", "I", "R", longitud=1, velocidad=1)
        servicio = ServicioConvoy(ServicioRutas(gm), salida="S", usar_peligro=False)

        decision = servicio.decidir("I", "E")

        self.assertEqual(decision.siguiente, "E")
        self.assertEqual(decision.resultado.ruta, ["I", "E", "S"])

    def test_avanzar_actualiza_posicion_y_tiempo(self):
        servicio = ServicioConvoy(
            ServicioRutas(self.crear_grafo_con_alternativa()),
            salida="S",
            usar_peligro=False,
        )

        nuevo_actual, nuevo_anterior, decision, tiempo = servicio.avanzar("I", "E")

        self.assertEqual(nuevo_actual, "S")
        self.assertEqual(nuevo_anterior, "I")
        self.assertEqual(decision.siguiente, "S")
        self.assertEqual(tiempo, 5.0)

    def test_simular_hasta_la_salida(self):
        servicio = ServicioConvoy(
            ServicioRutas(self.crear_grafo_con_alternativa()),
            salida="S",
            usar_peligro=False,
        )

        historial, tiempo_total = servicio.simular("I", anterior="E")

        self.assertEqual(tiempo_total, 5.0)
        self.assertEqual(historial[0][0], "I")
        self.assertEqual(historial[-1][0], "S")
        self.assertIsNone(historial[-1][1].siguiente)

    def test_en_la_salida(self):
        servicio = ServicioConvoy(
            ServicioRutas(self.crear_grafo_con_alternativa()),
            salida="S",
            usar_peligro=False,
        )

        decision = servicio.decidir("S", "I")

        self.assertIsNone(decision.siguiente)
        self.assertEqual(decision.motivo, "en la salida")

    def test_sin_ruta(self):
        gm = Grafo("GM")
        gm.agregar_vertice("E", 0, 0, "entrada")
        gm.agregar_vertice("I", 6, 0, "interseccion")
        gm.agregar_vertice("S", 6, 8, "salida")
        gm.agregar_corredor("EI", "E", "I", longitud=6, velocidad=2)

        servicio = ServicioConvoy(
            ServicioRutas(gm),
            salida="S",
            usar_peligro=False,
        )

        decision = servicio.decidir("I", "E")

        self.assertIsNone(decision.siguiente)
        self.assertEqual(decision.motivo, "sin ruta")


if __name__ == "__main__":
    unittest.main()
