import unittest

from modelo.grafos import Grafo
from modelo.unidades import Convoy, Maquina, Soldado, Torre


class PruebaUnidades(unittest.TestCase):
    def crear_grafo(self):
        gm = Grafo("GM")
        gm.agregar_vertice("E", 0, 0, "entrada")
        gm.agregar_vertice("S", 10, 20, "salida")
        return gm

    def test_maquina_pierde_hp(self):
        maquina = Maquina("M1", "camion", 100, 50)

        self.assertFalse(maquina.recibir_dano(60))
        self.assertEqual(maquina.hp_actual, 40)
        self.assertTrue(maquina.viva)

    def test_maquina_muere_una_sola_vez(self):
        maquina = Maquina("M1", "camion", 100, 50)

        self.assertTrue(maquina.recibir_dano(100))
        self.assertFalse(maquina.viva)
        self.assertFalse(maquina.recibir_dano(10))
        self.assertEqual(maquina.hp_actual, 0)

    def test_maquina_desde_catalogo(self):
        maquina = Maquina.desde_tipo("M1", "tanque")

        self.assertEqual(maquina.hp_maximo, 200)
        self.assertEqual(maquina.recompensa, 150)

    def test_maquina_rechaza_hp_invalido(self):
        with self.assertRaises(ValueError):
            Maquina("M1", "camion", 100, 50, hp_actual=101)

    def test_soldado_desde_catalogo(self):
        soldado = Soldado.desde_tipo("S1", "infanteria")

        self.assertEqual(soldado.dano, 10)
        self.assertEqual(soldado.alcance_base, 5)
        self.assertEqual(soldado.frecuencia, 1)

    def test_soldado_rechaza_frecuencia_cero(self):
        with self.assertRaises(ValueError):
            Soldado("S1", "infanteria", 10, 5, 0)

    def test_torre_respeta_capacidad(self):
        torre = Torre("T1", "E", capacidad=1)
        primero = Soldado.desde_tipo("S1", "infanteria")
        segundo = Soldado.desde_tipo("S2", "infanteria")

        self.assertTrue(torre.agregar(primero))
        self.assertFalse(torre.agregar(segundo))
        self.assertEqual(torre.ocupados, 1)

        torre.quitar(primero)
        self.assertTrue(torre.agregar(segundo))
        self.assertIsNone(primero.torre)

    def test_torre_mueve_soldado_entre_torres(self):
        torre_a = Torre("T1", "E", capacidad=1)
        torre_b = Torre("T2", "S", capacidad=1)
        soldado = Soldado.desde_tipo("S1", "infanteria")

        torre_a.agregar(soldado)
        torre_b.agregar(soldado)

        self.assertIs(soldado.torre, torre_b)
        self.assertEqual(torre_a.ocupados, 0)
        self.assertEqual(torre_b.ocupados, 1)

    def test_convoy_comparte_posicion(self):
        maquinas = [
            Maquina.desde_tipo("M1", "tanque"),
            Maquina.desde_tipo("M2", "camion"),
        ]
        convoy = Convoy(maquinas, "E")

        self.assertFalse(hasattr(maquinas[0], "posicion"))
        self.assertFalse(hasattr(maquinas[1], "posicion"))
        self.assertEqual(convoy.vivos(), maquinas)

    def test_convoy_interpola_dentro_del_tramo(self):
        maquinas = [Maquina.desde_tipo("M1", "camion")]
        convoy = Convoy(maquinas, "E")
        gm = self.crear_grafo()

        convoy.iniciar_tramo("E", "S", tiempo_inicio=0, duracion=10)

        inicio = convoy.posicion_en(0, gm)
        medio = convoy.posicion_en(5, gm)
        final = convoy.posicion_en(10, gm)

        self.assertEqual((inicio["x"], inicio["y"]), (0, 0))
        self.assertEqual((medio["x"], medio["y"]), (5, 10))
        self.assertAlmostEqual(medio["progreso"], 0.5)
        self.assertEqual((final["x"], final["y"]), (10, 20))
        self.assertAlmostEqual(final["progreso"], 1.0)

    def test_convoy_termina_tramo(self):
        maquinas = [Maquina.desde_tipo("M1", "camion")]
        convoy = Convoy(maquinas, "E")
        gm = self.crear_grafo()
        convoy.iniciar_tramo("E", "S", tiempo_inicio=0, duracion=10)

        destino = convoy.terminar_tramo()

        self.assertEqual(destino, "S")
        self.assertEqual(convoy.posicion, "S")
        self.assertEqual(convoy.anterior, "E")
        self.assertFalse(convoy.en_tramo)
        self.assertEqual(convoy.posicion_en(10, gm)["x"], 10)

    def test_convoy_valida_tramo(self):
        maquinas = [Maquina.desde_tipo("M1", "camion")]
        convoy = Convoy(maquinas, "E")

        with self.assertRaises(ValueError):
            convoy.iniciar_tramo("S", "E", 0, 10)

        convoy.iniciar_tramo("E", "S", 0, 10)

        with self.assertRaises(ValueError):
            convoy.iniciar_tramo("E", "S", 1, 10)

    def test_convoy_rechaza_ids_duplicados(self):
        maquina = Maquina.desde_tipo("M1", "camion")

        with self.assertRaises(ValueError):
            Convoy([maquina, maquina], "E")

    def test_convoy_detecta_todos_muertos(self):
        maquinas = [
            Maquina.desde_tipo("M1", "camion"),
            Maquina.desde_tipo("M2", "camion"),
        ]
        convoy = Convoy(maquinas, "E")

        maquinas[0].recibir_dano(1000)

        self.assertFalse(convoy.todos_muertos())
        maquinas[1].recibir_dano(1000)
        self.assertTrue(convoy.todos_muertos())


if __name__ == "__main__":
    unittest.main()
