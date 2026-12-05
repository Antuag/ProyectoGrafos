import unittest

from modelo.entidades import Defensor
from modelo.grafos import Grafo
from modelo.peligro import peligro_corredor, peso_corredor, punto_medio, tasa_danio


class PruebaPeligro(unittest.TestCase):
    def setUp(self):
        self.gm = Grafo("GM")
        self.gm.agregar_vertice("E", 0, 0, "entrada")
        self.gm.agregar_vertice("I", 6, 0, "interseccion")
        self.gm.agregar_corredor("C1", "E", "I", longitud=6, velocidad=2)

    def test_punto_medio(self):
        self.assertEqual(punto_medio(self.gm, "C1"), (3.0, 0.0))

    def test_tasa_danio_en_los_tres_puntos(self):
        defensor = Defensor(3, 0, 10, 1, 5)

        self.assertEqual(tasa_danio((0, 0), [defensor]), 10.0)
        self.assertEqual(tasa_danio((3, 0), [defensor]), 10.0)
        self.assertEqual(tasa_danio((6, 0), [defensor]), 10.0)

    def test_peligro_del_corredor(self):
        defensor = Defensor(3, 0, 10, 1, 5)

        # t(C1) = 6 / 2 = 3. Average damage rate = 10. P = 10 * 3 = 30.
        self.assertEqual(peligro_corredor(self.gm, "C1", [defensor]), 30.0)

    def test_peso_con_peligro(self):
        defensor = Defensor(3, 0, 10, 1, 5)

        # w = t + alpha * P = 3 + 0.1 * 30 = 6.
        self.assertEqual(
            peso_corredor(self.gm, "C1", [defensor], alpha=0.1),
            6.0,
        )

    def test_defensor_fuera_de_alcance(self):
        defensor = Defensor(100, 100, 10, 1, 1)

        self.assertEqual(peligro_corredor(self.gm, "C1", [defensor]), 0.0)

    def test_sin_defensores(self):
        self.assertEqual(peligro_corredor(self.gm, "C1", []), 0.0)


if __name__ == "__main__":
    unittest.main()
