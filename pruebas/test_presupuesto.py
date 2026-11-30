import unittest

from modelo.presupuesto import Presupuesto


class PruebaPresupuesto(unittest.TestCase):
    def test_reserva_mueve_dinero(self):
        presupuesto = Presupuesto(100)

        id_reserva = presupuesto.reservar(30, "Compra")

        self.assertEqual(id_reserva, "R1")
        self.assertEqual(presupuesto.disponible, 70)
        self.assertEqual(presupuesto.reservado, 30)
        self.assertEqual(presupuesto.total, 100)

    def test_reserva_sin_saldo_falla(self):
        presupuesto = Presupuesto(20)

        self.assertIsNone(presupuesto.reservar(21, "Compra"))
        self.assertEqual(presupuesto.disponible, 20)
        self.assertEqual(presupuesto.reservado, 0)

    def test_confirmar_convierte_en_gasto(self):
        presupuesto = Presupuesto(100)
        id_reserva = presupuesto.reservar(30, "Compra")

        self.assertTrue(presupuesto.confirmar(id_reserva))

        self.assertEqual(presupuesto.disponible, 70)
        self.assertEqual(presupuesto.reservado, 0)
        self.assertEqual(presupuesto.gastado, 30)
        self.assertTrue(presupuesto.confirmar(id_reserva) is False)

    def test_liberar_devuelve_el_dinero(self):
        presupuesto = Presupuesto(100)
        id_reserva = presupuesto.reservar(40, "Vuelo")

        self.assertTrue(presupuesto.liberar(id_reserva))

        self.assertEqual(presupuesto.disponible, 100)
        self.assertEqual(presupuesto.reservado, 0)
        self.assertEqual(presupuesto.gastado, 0)

    def test_ingreso_aumenta_el_disponible(self):
        presupuesto = Presupuesto(10)

        presupuesto.ingresar(50, "Recompensa")

        self.assertEqual(presupuesto.disponible, 60)
        self.assertEqual(presupuesto.total, 60)

    def test_historial_registra_operaciones(self):
        presupuesto = Presupuesto(100)
        id_reserva = presupuesto.reservar(30, "Compra", tiempo=1)
        presupuesto.confirmar(id_reserva, tiempo=2)
        presupuesto.ingresar(50, "Recompensa", tiempo=3)

        tipos = [movimiento.tipo for movimiento in presupuesto.historial]

        self.assertEqual(tipos, ["reserva", "confirmacion", "ingreso"])
        self.assertEqual(presupuesto.historial[0].tiempo, 1.0)
        self.assertEqual(presupuesto.historial[-1].disponible, 120)

    def test_nunca_queda_negativo(self):
        presupuesto = Presupuesto(100)
        presupuesto.reservar(100, "Todo")

        self.assertIsNone(presupuesto.reservar(1, "Extra"))
        self.assertGreaterEqual(presupuesto.disponible, 0)
        self.assertGreaterEqual(presupuesto.reservado, 0)

    def test_rechaza_montos_invalidos(self):
        presupuesto = Presupuesto(100)

        with self.assertRaises(ValueError):
            presupuesto.reservar(0, "Nada")
        with self.assertRaises(ValueError):
            presupuesto.reservar(-5, "Negativo")
        with self.assertRaises(ValueError):
            presupuesto.ingresar(0, "Nada")

    def test_reserva_desconocida(self):
        presupuesto = Presupuesto(100)

        self.assertFalse(presupuesto.confirmar("R99"))
        self.assertFalse(presupuesto.liberar("R99"))


if __name__ == "__main__":
    unittest.main()
