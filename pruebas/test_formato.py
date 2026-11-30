import unittest

from interfaz.formato_ruta import (
    formatear_estado_puentes,
    formatear_resultado,
    formatear_rutas_por_medio,
)
from modelo.grafos import Grafo
from servicios.rutas import ServicioRutas


class PruebaFormatoRuta(unittest.TestCase):
    def crear_gm(self):
        gm = Grafo("GM")
        gm.agregar_vertice("E", 0, 0, "entrada")
        gm.agregar_vertice("I", 6, 0, "interseccion")
        gm.agregar_vertice("S", 6, 8, "salida")
        gm.agregar_corredor("C1", "E", "I", longitud=6, velocidad=2)
        gm.agregar_corredor("C2", "I", "S", longitud=8, velocidad=2)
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

    def test_muestra_tiempo(self):
        servicio = ServicioRutas(self.crear_gm())

        texto = formatear_resultado(servicio.camino_minimo("E", "S"))

        self.assertIn("Ruta: E -> I -> S", texto)
        self.assertIn("Tiempo de viaje: 7.00 s", texto)

    def test_muestra_sin_ruta(self):
        servicio = ServicioRutas(self.crear_gm())

        texto = formatear_resultado(servicio.camino_minimo("X", "S"))

        self.assertEqual(texto, "Sin ruta disponible")

    def test_muestra_estado_de_puente(self):
        ge = self.crear_ge()
        servicio = ServicioRutas(ge)

        texto = formatear_rutas_por_medio(servicio.rutas_por_medio("B", "A"))
        estado = formatear_estado_puentes(servicio.estado_puentes())

        self.assertIn("Ruta PIE", texto)
        self.assertIn("Ruta MOTO", texto)
        self.assertIn("Tiempo de viaje: 2.00 s", texto)
        self.assertIn("Puente P1: habilitado (2/2)", texto)
        self.assertEqual(estado, "P1: habilitado (2/2)")


if __name__ == "__main__":
    unittest.main()
