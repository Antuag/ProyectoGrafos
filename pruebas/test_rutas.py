import unittest

from modelo.entidades import Defensor
from modelo.grafos import Grafo
from servicios.rutas import ResultadoRuta, ServicioRutas


class PruebaServicioRutas(unittest.TestCase):
    def crear_gm(self):
        gm = Grafo("GM")
        gm.agregar_vertice("E", 0, 0, "entrada")
        gm.agregar_vertice("I", 6, 0, "interseccion")
        gm.agregar_vertice("S", 6, 8, "salida")
        gm.agregar_corredor("C1", "E", "I", longitud=6, velocidad=2)
        gm.agregar_corredor("C2", "I", "S", longitud=8, velocidad=2)
        gm.agregar_corredor("C3", "E", "S", longitud=10, velocidad=1)
        return gm

    def crear_ge(self):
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
        return ge

    def test_ruta_inicial_del_laberinto(self):
        servicio = ServicioRutas(self.crear_gm())

        resultado = servicio.camino_minimo("E", "S")

        self.assertEqual(resultado.ruta, ["E", "I", "S"])
        self.assertEqual(resultado.tiempo, 7.0)
        self.assertEqual(resultado.costo, 7.0)
        self.assertEqual(resultado.peligro, 0.0)
        self.assertEqual(
            [tramo.id_arista for tramo in resultado.tramos],
            ["C1", "C2"],
        )

    def test_rutas_por_medio_en_ge(self):
        servicio = ServicioRutas(self.crear_ge())

        resultados = servicio.rutas_por_medio("B", "A")

        self.assertEqual(set(resultados), {"pie", "moto"})
        self.assertEqual(resultados["pie"].tiempo, 5.0)
        self.assertEqual(resultados["moto"].tiempo, 2.0)
        self.assertEqual(resultados["pie"].ruta, ["B", "A"])
        self.assertEqual(resultados["moto"].ruta, ["B", "A"])

    def test_puente_muestra_su_estado(self):
        ge = self.crear_ge()
        servicio = ServicioRutas(ge)

        resultado = servicio.camino_minimo("B", "A", "moto")
        puente = resultado.tramos[0]

        self.assertEqual(puente.id_arista, "P1")
        self.assertEqual(puente.tipo, "puente")
        self.assertTrue(puente.habilitada)
        self.assertEqual(puente.resistencia_actual, 2)
        self.assertEqual(puente.resistencia_maxima, 2)

        estado = servicio.estado_puentes()["P1"]
        self.assertTrue(estado.habilitada)
        self.assertEqual(estado.resistencia_actual, 2)

    def test_puente_destruido_no_permite_rutas(self):
        ge = self.crear_ge()
        servicio = ServicioRutas(ge)

        ge.finalizar_cruce_moto("P1")
        ge.finalizar_cruce_moto("P1")

        for medio in ("pie", "moto"):
            resultado = servicio.camino_minimo("B", "A", medio)
            self.assertEqual(resultado.ruta, [])
            self.assertEqual(resultado.tiempo, float("inf"))

        estado = servicio.estado_puentes()["P1"]
        self.assertFalse(estado.habilitada)
        self.assertEqual(estado.resistencia_actual, 0)

        ge.finalizar_reparacion("P1")

        resultado = servicio.camino_minimo("B", "A", "moto")
        self.assertEqual(resultado.ruta, ["B", "A"])
        self.assertEqual(resultado.tiempo, 2.0)

    def test_ruta_con_peligro_puede_cambiar(self):
        gm = self.crear_gm()
        defensores = [Defensor(3, 0, 10, 1, 1)]
        servicio = ServicioRutas(gm, alpha=0.5, defensores=defensores)

        sin_peligro = servicio.camino_minimo("E", "S")
        con_peligro = servicio.camino_minimo("E", "S", usar_peligro=True)

        self.assertEqual(sin_peligro.ruta, ["E", "I", "S"])
        self.assertEqual(con_peligro.ruta, ["E", "S"])
        self.assertEqual(con_peligro.tiempo, 10.0)
        self.assertEqual(con_peligro.costo, 10.0)

    def test_tiempo_y_costo_separados_con_peligro(self):
        gm = self.crear_gm()
        defensores = [Defensor(3, 0, 10, 1, 1)]
        servicio = ServicioRutas(gm, alpha=0.5, defensores=defensores)

        resultado = servicio.camino_minimo("E", "I", usar_peligro=True)

        self.assertEqual(resultado.tiempo, 3.0)
        self.assertEqual(resultado.peligro, 10.0)
        self.assertEqual(resultado.costo, 8.0)

    def test_inicio_igual_a_fin(self):
        servicio = ServicioRutas(self.crear_gm())

        resultado = servicio.camino_minimo("E", "E")

        self.assertEqual(resultado.ruta, ["E"])
        self.assertEqual(resultado.tiempo, 0.0)
        self.assertEqual(resultado.costo, 0.0)

    def test_vertice_inexistente(self):
        servicio = ServicioRutas(self.crear_gm())

        resultado = servicio.camino_minimo("X", "S")

        self.assertIsInstance(resultado, ResultadoRuta)
        self.assertEqual(resultado.ruta, [])
        self.assertEqual(resultado.tiempo, float("inf"))


if __name__ == "__main__":
    unittest.main()
