import unittest

from modelo.grafos import Grafo
from modelo.presupuesto import Presupuesto
from modelo.unidades import Convoy, Maquina, Soldado, Torre
from simulacion.partida import MotorPartida


class PruebaMotorPartida(unittest.TestCase):
    def crear_grafo(self, tiempo_ei=2, tiempo_is=2):
        gm = Grafo("GM")
        gm.agregar_vertice("E", 0, 0, "entrada")
        gm.agregar_vertice("I", 10, 0, "interseccion")
        gm.agregar_vertice("S", 10, 10, "salida")
        gm.agregar_corredor("EI", "E", "I", longitud=tiempo_ei, velocidad=1)
        gm.agregar_corredor("IS", "I", "S", longitud=tiempo_is, velocidad=1)
        return gm

    def crear_convoy(self, hp=(100,)):
        maquinas = [
            Maquina(f"M{indice + 1}", "camion", 100, 50, hp_actual=valor)
            for indice, valor in enumerate(hp)
        ]
        return Convoy(maquinas, "E")

    def test_convoy_avanza_y_llega_a_la_salida(self):
        motor = MotorPartida(self.crear_grafo(), self.crear_convoy())

        motor.correr()
        estado = motor.snapshot()

        self.assertAlmostEqual(estado.tiempo, 4.0)
        self.assertEqual(estado.convoy["posicion"], "S")
        self.assertEqual(estado.motivo_cierre, "en la salida")
        self.assertIsNone(estado.resultado)

    def test_llegadas_recalculan_en_cada_vertice(self):
        motor = MotorPartida(self.crear_grafo(), self.crear_convoy())

        motor.correr()

        llegadas = [
            evento["tiempo"]
            for evento in motor.eventos
            if evento["tipo"] == "LLEGADA"
        ]
        self.assertEqual(llegadas, [2.0, 4.0])

    def test_ataque_se_procesa_antes_que_la_llegada(self):
        torre = Torre("T1", "E", capacidad=1)
        torre.agregar(Soldado("A1", "artillero", 1000, 100, 0.5))
        motor = MotorPartida(
            self.crear_grafo(),
            self.crear_convoy(),
            torres=[torre],
        )

        motor.correr()
        estado = motor.snapshot()

        self.assertEqual(estado.maquinas[0]["hp_actual"], 0)
        self.assertEqual(estado.motivo_cierre, "sin maquinas")
        self.assertFalse(
            any(evento["tipo"] == "LLEGADA" for evento in motor.eventos)
        )
        ataques = [
            evento for evento in motor.eventos if evento["tipo"] == "ATAQUE"
        ]
        self.assertEqual(len(ataques), 1)
        self.assertEqual(ataques[0]["tiempo"], 2.0)

    def test_recompensa_se_paga_una_sola_vez(self):
        torre = Torre("T1", "E", capacidad=1)
        torre.agregar(Soldado("A1", "infanteria", 100, 100, 1.0))
        presupuesto = Presupuesto(0)
        motor = MotorPartida(
            self.crear_grafo(),
            self.crear_convoy(),
            torres=[torre],
            presupuesto=presupuesto,
        )

        motor.correr()

        bajas = [
            evento for evento in motor.eventos if evento["tipo"] == "BAJA"
        ]
        self.assertEqual(len(bajas), 1)
        self.assertEqual(presupuesto.disponible, 50)
        self.assertEqual(motor.snapshot().presupuesto["disponible"], 50)

    def test_compra_usa_reserva_y_descuenta(self):
        presupuesto = Presupuesto(150)
        motor = MotorPartida(
            self.crear_grafo(),
            self.crear_convoy(),
            presupuesto=presupuesto,
        )

        soldado = motor.comprar_soldado("infanteria")

        self.assertIsNotNone(soldado)
        self.assertEqual(presupuesto.disponible, 50)
        self.assertEqual(presupuesto.reservado, 0)
        self.assertEqual(presupuesto.gastado, 100)
        self.assertIn(soldado, motor.soldados_en_base)

    def test_compra_sin_dinero_no_crea_soldado(self):
        presupuesto = Presupuesto(50)
        motor = MotorPartida(
            self.crear_grafo(),
            self.crear_convoy(),
            presupuesto=presupuesto,
        )

        soldado = motor.comprar_soldado("infanteria")

        self.assertIsNone(soldado)
        self.assertEqual(len(motor.soldados), 0)
        self.assertEqual(presupuesto.disponible, 50)
        self.assertTrue(
            any(
                evento["tipo"] == "COMPRA_RECHAZADA"
                for evento in motor.eventos
            )
        )

    def test_compra_programada(self):
        presupuesto = Presupuesto(100)
        motor = MotorPartida(
            self.crear_grafo(),
            self.crear_convoy(),
            presupuesto=presupuesto,
        )
        motor.programar_compra("infanteria", 0.5)

        motor.correr()

        self.assertEqual(len(motor.soldados), 1)
        self.assertEqual(presupuesto.disponible, 0)
        self.assertTrue(
            any(evento["tipo"] == "COMPRA" for evento in motor.eventos)
        )

    def test_compra_en_torre(self):
        torre = Torre("T1", "E", capacidad=2)
        presupuesto = Presupuesto(100)
        motor = MotorPartida(
            self.crear_grafo(),
            self.crear_convoy(),
            torres=[torre],
            presupuesto=presupuesto,
        )

        soldado = motor.comprar_soldado("infanteria", torre="T1")

        self.assertIsNotNone(soldado)
        self.assertIs(soldado.torre, torre)
        self.assertIn(soldado, torre.soldados)

    def test_compra_en_torre_llena_se_rechaza(self):
        torre = Torre(
            "T1",
            "E",
            capacidad=1,
            soldados=[Soldado.desde_tipo("A1", "infanteria")],
        )
        presupuesto = Presupuesto(100)
        motor = MotorPartida(
            self.crear_grafo(),
            self.crear_convoy(),
            torres=[torre],
            presupuesto=presupuesto,
        )

        soldado = motor.comprar_soldado("infanteria", torre="T1")

        self.assertIsNone(soldado)
        self.assertEqual(presupuesto.disponible, 100)
        self.assertEqual(torre.ocupados, 1)

    def test_incorporar_soldado_respeta_capacidad(self):
        torre = Torre(
            "T1",
            "E",
            capacidad=1,
            soldados=[Soldado.desde_tipo("A1", "infanteria")],
        )
        motor = MotorPartida(
            self.crear_grafo(),
            self.crear_convoy(),
            torres=[torre],
        )
        segundo = Soldado.desde_tipo("S2", "infanteria")

        self.assertFalse(motor.incorporar_soldado(segundo, torre))
        self.assertIsNone(segundo.torre)

    def test_reservas_de_dinero_para_melisa(self):
        presupuesto = Presupuesto(1000)
        motor = MotorPartida(
            self.crear_grafo(),
            self.crear_convoy(),
            presupuesto=presupuesto,
        )

        id_reserva = motor.reservar_dinero(500, "Vuelo", referencia="OP-1")
        self.assertEqual(presupuesto.disponible, 500)
        self.assertEqual(presupuesto.reservado, 500)
        self.assertTrue(motor.liberar_reserva(id_reserva))
        self.assertEqual(presupuesto.disponible, 1000)

        id_reserva = motor.reservar_dinero(400, "Vuelo")
        self.assertTrue(motor.confirmar_reserva(id_reserva))
        self.assertEqual(presupuesto.disponible, 600)
        self.assertEqual(presupuesto.gastado, 400)

    def test_snapshot_a_mitad_del_corredor(self):
        motor = MotorPartida(self.crear_grafo(), self.crear_convoy())

        motor.correr(hasta=1)
        estado = motor.snapshot()

        self.assertAlmostEqual(estado.tiempo, 1.0)
        self.assertEqual(estado.convoy["vertice"], "E")
        self.assertTrue(estado.convoy["en_tramo"])
        self.assertAlmostEqual(estado.convoy["progreso"], 0.5)
        self.assertAlmostEqual(estado.convoy["x"], 5.0)
        self.assertAlmostEqual(estado.convoy["y"], 0.0)
        self.assertEqual(len(estado.maquinas), 1)
        self.assertEqual(estado.presupuesto["disponible"], 0)
        self.assertIsNone(estado.resultado)

    def test_limite_de_tiempo(self):
        motor = MotorPartida(
            self.crear_grafo(tiempo_ei=400, tiempo_is=1),
            self.crear_convoy(),
        )

        motor.correr()
        estado = motor.snapshot()

        self.assertAlmostEqual(estado.tiempo, 300.0)
        self.assertEqual(estado.motivo_cierre, "limite de tiempo")

    def test_evento_en_el_pasado_se_rechaza(self):
        motor = MotorPartida(self.crear_grafo(), self.crear_convoy())
        motor.correr(hasta=2)

        with self.assertRaises(ValueError):
            motor.programar_evento(1, "EXTERNO")

    def test_evento_externo_se_despacha(self):
        motor = MotorPartida(self.crear_grafo(), self.crear_convoy())
        recibidos = []

        def manejador(motor_partida, evento):
            recibidos.append((motor_partida.reloj.tiempo, evento.datos))

        motor.registrar_manejador("EXTERNO", manejador)
        motor.programar_evento(1.0, "EXTERNO", {"valor": 7})

        motor.correr(hasta=1.0)

        self.assertEqual(recibidos, [(1.0, {"valor": 7})])

    def test_convoy_sin_ruta(self):
        gm = Grafo("GM")
        gm.agregar_vertice("E", 0, 0, "entrada")
        gm.agregar_vertice("S", 10, 10, "salida")
        motor = MotorPartida(gm, self.crear_convoy())

        motor.correr()
        estado = motor.snapshot()

        self.assertEqual(estado.motivo_cierre, "sin ruta")
        self.assertAlmostEqual(estado.tiempo, 0.0)

    def test_convoy_que_inicia_en_la_salida(self):
        gm = self.crear_grafo()
        convoy = self.crear_convoy()
        convoy.posicion = "S"
        motor = MotorPartida(gm, convoy)

        motor.correr()
        estado = motor.snapshot()

        self.assertEqual(estado.motivo_cierre, "en la salida")
        self.assertAlmostEqual(estado.tiempo, 0.0)


if __name__ == "__main__":
    unittest.main()
