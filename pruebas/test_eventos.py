import unittest

from simulacion.eventos import (
    PRIORIDAD_ATAQUE,
    PRIORIDAD_LLEGADA,
    ColaEventos,
)


class PruebaColaEventos(unittest.TestCase):
    def test_ordena_por_tiempo(self):
        cola = ColaEventos()
        cola.programar(3, "TERCERO")
        cola.programar(1, "PRIMERO")
        cola.programar(2, "SEGUNDO")

        tipos = [cola.siguiente().tipo for _ in range(3)]

        self.assertEqual(tipos, ["PRIMERO", "SEGUNDO", "TERCERO"])

    def test_prioridad_gana_en_el_mismo_tiempo(self):
        cola = ColaEventos()
        cola.programar(2, "LLEGADA", prioridad=PRIORIDAD_LLEGADA)
        cola.programar(2, "ATAQUE", prioridad=PRIORIDAD_ATAQUE)

        self.assertEqual(cola.siguiente().tipo, "ATAQUE")

    def test_secuencia_desempata(self):
        cola = ColaEventos()
        cola.programar(2, "PRIMERO")
        cola.programar(2, "SEGUNDO")

        self.assertEqual(cola.siguiente().tipo, "PRIMERO")
        self.assertEqual(cola.siguiente().tipo, "SEGUNDO")

    def test_evento_en_el_pasado_se_rechaza(self):
        cola = ColaEventos(5)

        with self.assertRaises(ValueError):
            cola.programar(4, "TARDE")

    def test_tiempo_actual_rechaza_pasado(self):
        cola = ColaEventos()

        with self.assertRaises(ValueError):
            cola.programar(9, "TARDE", tiempo_actual=10)

    def test_cima_no_saca_el_evento(self):
        cola = ColaEventos()
        cola.programar(1, "UNO")

        self.assertEqual(cola.cima().tipo, "UNO")
        self.assertEqual(len(cola), 1)
        self.assertEqual(cola.siguiente().tipo, "UNO")
        self.assertTrue(cola.vacia())

    def test_conserva_los_datos(self):
        cola = ColaEventos()
        cola.programar(1, "EVENTO", datos={"valor": 7})

        self.assertEqual(cola.siguiente().datos, {"valor": 7})

    def test_rechaza_tiempo_negativo(self):
        cola = ColaEventos()

        with self.assertRaises(ValueError):
            cola.programar(-1, "EVENTO")

    def test_rechaza_tipo_vacio(self):
        cola = ColaEventos()

        with self.assertRaises(ValueError):
            cola.programar(1, "   ")

    def test_rechaza_prioridad_booleana(self):
        cola = ColaEventos()

        with self.assertRaises(ValueError):
            cola.programar(1, "EVENTO", prioridad=True)


if __name__ == "__main__":
    unittest.main()
