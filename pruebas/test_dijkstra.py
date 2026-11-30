import unittest

from algoritmos.dijkstra import dijkstra, reconstruir_ruta


class PruebaDijkstra(unittest.TestCase):
    def setUp(self):
        self.vecinos = {
            "E": {"I": 3.0, "S": 10.0},
            "I": {"E": 3.0, "S": 4.0},
            "S": {"E": 10.0, "I": 4.0},
        }

    def test_ruta_minima(self):
        distancias, anteriores = dijkstra("E", lambda v: self.vecinos[v])

        self.assertEqual(distancias["S"], 7.0)
        self.assertEqual(reconstruir_ruta(anteriores, "E", "S"), ["E", "I", "S"])

    def test_inicio_igual_fin(self):
        distancias, anteriores = dijkstra("E", lambda v: self.vecinos[v])

        self.assertEqual(distancias["E"], 0)
        self.assertEqual(reconstruir_ruta(anteriores, "E", "E"), ["E"])

    def test_vertice_inalcanzable(self):
        vecinos = {
            "A": {"B": 1.0},
            "B": {"A": 1.0},
            "C": {},
        }

        distancias, anteriores = dijkstra("A", lambda v: vecinos[v])

        self.assertNotIn("C", distancias)
        self.assertEqual(reconstruir_ruta(anteriores, "A", "C"), [])

    def test_peso_negativo(self):
        with self.assertRaises(ValueError):
            dijkstra("A", lambda v: {"B": -1.0})

    def test_peso_no_finito(self):
        with self.assertRaises(ValueError):
            dijkstra("A", lambda v: {"B": float("inf")})


if __name__ == "__main__":
    unittest.main()
