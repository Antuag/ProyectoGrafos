import unittest

from simulacion.reloj import Reloj


class PruebaReloj(unittest.TestCase):
    def test_inicia_en_cero(self):
        self.assertEqual(Reloj().tiempo, 0.0)

    def test_inicia_con_valor(self):
        self.assertEqual(Reloj(5.5).tiempo, 5.5)

    def test_avanza(self):
        reloj = Reloj()

        reloj.avanzar_a(2.5)

        self.assertEqual(reloj.tiempo, 2.5)

    def test_no_retrocede(self):
        reloj = Reloj(5)

        with self.assertRaises(ValueError):
            reloj.avanzar_a(4.9)

    def test_rechaza_tiempo_inicial_negativo(self):
        with self.assertRaises(ValueError):
            Reloj(-1)

    def test_rechaza_tiempo_infinito(self):
        with self.assertRaises(ValueError):
            Reloj(float("inf"))

    def test_rechaza_booleano(self):
        with self.assertRaises(ValueError):
            Reloj(True)


if __name__ == "__main__":
    unittest.main()
