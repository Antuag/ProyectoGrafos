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
        self.assertEqual(estado.resultado, "Derrota")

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
        self.assertEqual(estado.resultado, "Victoria por eliminación")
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
        self.assertEqual(motor.soldados_en_base, motor.soldados)
        self.assertEqual(presupuesto.disponible, 0)
        self.assertTrue(
            any(evento["tipo"] == "COMPRA" for evento in motor.eventos)
        )

    def test_soldado_comprado_ataca_despues_de_llegar(self):
        torre = Torre("T1", "I", capacidad=1)
        presupuesto = Presupuesto(100)
        motor = MotorPartida(
            self.crear_grafo(),
            self.crear_convoy(),
            torres=[torre],
            presupuesto=presupuesto,
        )

        soldado = motor.comprar_soldado("infanteria")
        self.assertEqual(motor.soldados_en_base, [soldado])
        self.assertTrue(torre.reservar_plaza(soldado))
        self.assertEqual(torre.ocupados, 0)
        self.assertEqual(torre.reservados, 1)
        otro = Soldado.desde_tipo("S2", "infanteria")
        self.assertFalse(motor.incorporar_soldado(otro, torre))

        def llegada(partida, evento):
            partida.incorporar_soldado(soldado, torre, evento.tiempo)

        motor.registrar_manejador("LLEGADA_SOLDADO", llegada)
        motor.programar_evento(1.0, "LLEGADA_SOLDADO")
        motor.correr(hasta=1.5)

        self.assertIs(soldado.torre, torre)
        self.assertEqual(motor.soldados_en_base, [])
        self.assertEqual(motor.convoy.maquinas[0].hp_actual, 100)
        self.assertEqual(torre.ocupados, 1)
        self.assertEqual(torre.reservados, 0)

        motor.ejecutar(hasta=2.0)
        self.assertEqual(motor.convoy.maquinas[0].hp_actual, 90)

    def test_torre_llena_no_impide_comprar_en_base(self):
        torre = Torre(
            "T1",
            "E",
            capacidad=1,
            soldados=[Soldado.desde_tipo("S1", "infanteria")],
        )
        presupuesto = Presupuesto(100)
        motor = MotorPartida(
            self.crear_grafo(),
            self.crear_convoy(),
            torres=[torre],
            presupuesto=presupuesto,
        )

        soldado = motor.comprar_soldado("infanteria")

        self.assertEqual(soldado.id, "S2")
        self.assertEqual(motor.soldados_en_base, [soldado])
        self.assertEqual(presupuesto.disponible, 0)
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
        self.assertNotIn(segundo, motor.soldados)

    def test_torres_se_agregan_solo_antes_de_iniciar(self):
        motor = MotorPartida(self.crear_grafo(), self.crear_convoy())
        torre = Torre("T1", "E")
        motor.agregar_torre(torre)
        motor.iniciar()

        with self.assertRaises(ValueError):
            motor.agregar_torre(Torre("T2", "I"))
        self.assertEqual(motor.torres, [torre])

    def test_torre_rechaza_capacidad_mayor_a_tres(self):
        with self.assertRaises(ValueError):
            Torre("T1", "E", capacidad=4)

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
        ruta = estado.convoy["ruta_elegida"]
        self.assertEqual(ruta["vertices"], ["E", "I", "S"])
        self.assertEqual(ruta["aristas"], ["EI", "IS"])
        self.assertEqual(ruta["tiempo"], 4.0)
        self.assertEqual(ruta["costo"], 4.0)
        self.assertEqual(ruta["peligro"], 0.0)
        self.assertEqual(ruta["motivo"], "ruta normal")
        self.assertEqual(estado.ultimos_eventos[-1]["datos"]["motivo"], ruta["motivo"])
        self.assertIn(ruta["explicacion"], estado.ultimos_eventos[-1]["detalle"])

    def test_snapshot_muestra_base_reservas_y_puentes_de_ge(self):
        ge = Grafo("GE")
        ge.agregar_vertice("B", 1, 1, "base")
        ge.agregar_vertice("T", 2, 1, "candidato", radio=3)
        ge.agregar_arista("P1", "B", "T", "puente", {"moto": 1}, resistencia_maxima=1)
        torre = Torre("T1", "T", x=2, y=1)
        motor = MotorPartida(
            self.crear_grafo(),
            self.crear_convoy(),
            torres=[torre],
            presupuesto=Presupuesto(100),
            grafo_ge=ge,
        )
        soldado = motor.comprar_soldado("infanteria")
        torre.reservar_plaza(soldado)
        antes = motor.snapshot()

        self.assertEqual(antes.soldados_en_base, [soldado.estado()])
        self.assertEqual(antes.torres[0]["reservados"], 1)
        self.assertEqual((antes.torres[0]["x"], antes.torres[0]["y"]), (2, 1))
        self.assertTrue(antes.puentes["P1"].habilitada)
        self.assertIsNone(antes.convoy["ruta_elegida"])

        ge.finalizar_cruce_moto("P1")
        despues = motor.snapshot()
        self.assertFalse(despues.puentes["P1"].habilitada)
        self.assertEqual(despues.puentes["P1"].resistencia_actual, 0)
        self.assertTrue(antes.puentes["P1"].habilitada)

        ge.finalizar_reparacion("P1")
        self.assertTrue(motor.snapshot().puentes["P1"].habilitada)

    def test_limite_de_tiempo(self):
        motor = MotorPartida(
            self.crear_grafo(tiempo_ei=400, tiempo_is=1),
            self.crear_convoy(),
        )

        motor.correr()
        estado = motor.snapshot()

        self.assertAlmostEqual(estado.tiempo, 300.0)
        self.assertEqual(estado.motivo_cierre, "limite de tiempo")
        self.assertEqual(estado.resultado, "Victoria por resistencia")

    def test_ataque_salida_y_limite_coinciden_en_el_segundo_300(self):
        casos = (
            (10, "Victoria por eliminación", ["ATAQUE", "BAJA", "FIN"]),
            (20, "Derrota", ["ATAQUE", "LLEGADA", "FIN"]),
        )
        for hp, resultado, tipos_esperados in casos:
            with self.subTest(hp=hp):
                defensor = Soldado("A1", "infanteria", 10, 0.5, 0.01)
                torre = Torre("T1", "S", soldados=[defensor])
                motor = MotorPartida(
                    self.crear_grafo(tiempo_ei=150, tiempo_is=150),
                    self.crear_convoy(hp=(hp,)),
                    torres=[torre],
                )
                motor.correr()
                estado = motor.snapshot()

                self.assertEqual(estado.tiempo, 300.0)
                self.assertEqual(estado.resultado, resultado)
                eventos_finales = [
                    evento for evento in motor.eventos if evento["tiempo"] == 300.0
                ]
                self.assertEqual([e["tipo"] for e in eventos_finales], tipos_esperados)
                self.assertEqual(eventos_finales[-1]["datos"]["resultado"], resultado)

    def test_el_estado_se_conserva_despues_del_fin(self):
        torre = Torre("T1", "E")
        motor = MotorPartida(
            self.crear_grafo(),
            self.crear_convoy(),
            torres=[torre],
            presupuesto=Presupuesto(500),
        )
        soldado = motor.comprar_soldado("infanteria")
        reserva = motor.reservar_dinero(100, "Vuelo")
        motor.programar_compra("infanteria", 5)
        motor.correr()
        estado_final = motor.snapshot()

        self.assertEqual(motor.ejecutar(hasta=10), 0)
        self.assertIsNone(motor.comprar_soldado("infanteria"))
        self.assertIsNone(motor.programar_compra("infanteria", 6))
        self.assertIsNone(motor.reservar_dinero(100, "Otro vuelo"))
        self.assertFalse(motor.confirmar_reserva(reserva))
        self.assertFalse(motor.liberar_reserva(reserva))
        self.assertFalse(motor.incorporar_soldado(soldado, torre))
        self.assertEqual(motor.snapshot(), estado_final)

    def test_evento_en_el_pasado_se_rechaza(self):
        motor = MotorPartida(self.crear_grafo(), self.crear_convoy())
        motor.correr(hasta=2)

        with self.assertRaises(ValueError):
            motor.programar_evento(1, "EXTERNO")

    def test_llegada_en_el_margen_de_redondeo_no_retrocede_el_reloj(self):
        motor = MotorPartida(self.crear_grafo(), self.crear_convoy())
        motor.correr(hasta=2.0 - 5e-10)

        estado = motor.snapshot()
        self.assertEqual(estado.tiempo, 2.0)
        self.assertEqual(estado.convoy["vertice"], "I")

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
        self.assertIsNone(estado.resultado)
        self.assertAlmostEqual(estado.tiempo, 0.0)

    def test_convoy_que_inicia_en_la_salida(self):
        gm = self.crear_grafo()
        convoy = self.crear_convoy()
        convoy.posicion = "S"
        motor = MotorPartida(gm, convoy)

        motor.correr()
        estado = motor.snapshot()

        self.assertEqual(estado.motivo_cierre, "en la salida")
        self.assertEqual(estado.resultado, "Derrota")
        self.assertAlmostEqual(estado.tiempo, 0.0)


if __name__ == "__main__":
    unittest.main()
