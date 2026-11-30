import unittest

from modelo.combate import (
    alcance_efectivo,
    aplicar_ataque,
    enemigos_en_alcance,
    posicion_torre,
    seleccionar_objetivo,
)
from modelo.grafos import Grafo
from modelo.unidades import Convoy, Maquina, Soldado, Torre


class PruebaCombate(unittest.TestCase):
    def crear_grafo(self):
        gm = Grafo("GM")
        gm.agregar_vertice("E", 0, 0, "entrada")
        gm.agregar_vertice("I", 10, 0, "interseccion")
        gm.agregar_vertice("S", 10, 10, "salida")
        gm.agregar_corredor("EI", "E", "I", longitud=10, velocidad=1)
        return gm

    def crear_convoy(self, hp=(100, 100)):
        maquinas = [
            Maquina(f"M{indice + 1}", "camion", 100, 50, hp_actual=valor)
            for indice, valor in enumerate(hp)
        ]
        return Convoy(maquinas, "E")

    def test_alcance_efectivo_usa_altura(self):
        torre = Torre("T1", "E", altura=2)
        soldado = Soldado("S1", "infanteria", 10, 10, 1)

        self.assertEqual(alcance_efectivo(soldado, torre, beta=0.5), 20)

    def test_posicion_torre_usa_vertice(self):
        gm = self.crear_grafo()
        torre = Torre("T1", "E")

        self.assertEqual(posicion_torre(gm, torre), (0, 0))

    def test_enemigos_en_alcance(self):
        gm = self.crear_grafo()
        convoy = self.crear_convoy()
        torre = Torre("T1", "E")
        convoy.iniciar_tramo("E", "I", 0, 10)

        self.assertEqual(len(enemigos_en_alcance(convoy, gm, torre, 6, 5)), 2)
        self.assertEqual(enemigos_en_alcance(convoy, gm, torre, 6, 8), [])

    def test_selecciona_menor_hp_y_desempata_por_id(self):
        maquinas = [
            Maquina("M3", "camion", 100, 50, hp_actual=50),
            Maquina("M1", "camion", 100, 50, hp_actual=50),
            Maquina("M2", "camion", 100, 50, hp_actual=100),
        ]

        objetivo = seleccionar_objetivo(maquinas)

        self.assertEqual(objetivo.id, "M1")

    def test_infanteria_ataca_a_uno(self):
        gm = self.crear_grafo()
        convoy = self.crear_convoy(hp=(100, 50))
        torre = Torre("T1", "E")
        soldado = Soldado("S1", "infanteria", 10, 5, 1)

        eliminadas = aplicar_ataque(soldado, torre, convoy, gm, 0)

        self.assertEqual(eliminadas, [])
        self.assertEqual(convoy.maquinas[0].hp_actual, 100)
        self.assertEqual(convoy.maquinas[1].hp_actual, 40)

    def test_artillero_dana_a_todos(self):
        gm = self.crear_grafo()
        convoy = self.crear_convoy(hp=(20, 20))
        torre = Torre("T1", "E")
        soldado = Soldado("S1", "artillero", 30, 5, 1)

        eliminadas = aplicar_ataque(soldado, torre, convoy, gm, 0)

        self.assertEqual({maquina.id for maquina in eliminadas}, {"M1", "M2"})
        self.assertTrue(convoy.todos_muertos())

    def test_fuera_de_alcance_no_hay_dano(self):
        gm = self.crear_grafo()
        convoy = self.crear_convoy()
        torre = Torre("T1", "E")
        soldado = Soldado("S1", "infanteria", 10, 1, 1)
        convoy.iniciar_tramo("E", "I", 0, 10)

        eliminadas = aplicar_ataque(soldado, torre, convoy, gm, 8)

        self.assertEqual(eliminadas, [])
        self.assertEqual(convoy.maquinas[0].hp_actual, 100)

    def test_ignora_maquinas_muertas(self):
        gm = self.crear_grafo()
        convoy = self.crear_convoy()
        convoy.maquinas[0].recibir_dano(1000)
        torre = Torre("T1", "E")
        soldado = Soldado("S1", "artillero", 10, 5, 1)

        objetivo = seleccionar_objetivo(convoy.maquinas)

        self.assertEqual(objetivo.id, "M2")
        aplicar_ataque(soldado, torre, convoy, gm, 0)
        self.assertFalse(convoy.maquinas[0].viva)
        self.assertEqual(convoy.maquinas[0].hp_actual, 0)


if __name__ == "__main__":
    unittest.main()
