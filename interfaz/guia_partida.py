from typing import NamedTuple


OBJETIVO = "Impide que una máquina viva llegue a la salida. Elimina el convoy o resiste 300 segundos."


class Indicacion(NamedTuple):
    titulo: str
    texto: str
    accion: str = ""


def presentar_escenario(guia):
    opciones = {
        "primer_envio": (
            "Entrenamiento · Tu primer refuerzo",
            "Compra infantería, envíala a Mirador y observa cómo defiende el laberinto.",
        ),
        "puente_y_vuelo": (
            "Operaciones · Puente y helicóptero",
            "Cruza en moto, desvía un soldado a pie, repara P1 y reparte un vuelo entre las torres.",
        ),
    }
    titulo, resumen = opciones.get(guia, ("Escenario libre", OBJETIVO))
    return Indicacion(titulo, resumen)


def _indicar_envio(ordenes, cantidad, medio, titulo, descripcion):
    if ordenes.origen != "Base":
        return Indicacion(titulo, "Pulsa Elegir origen y marca Base en el mapa.")
    if len(ordenes.seleccion) != cantidad:
        grupo = "un soldado" if cantidad == 1 else f"{cantidad} soldados"
        return Indicacion(titulo, f"Marca {grupo} en la lista de Base.")
    nombres = {"pie": "A pie", "moto": "Moto", "helicoptero": "Helicóptero"}
    if ordenes.medio != medio:
        return Indicacion(titulo, f"Elige {nombres[medio]} en el panel de órdenes.")
    if ordenes.destino != "Mirador":
        return Indicacion(titulo, "Marca Mirador en el mapa y revisa la orden en el panel.")
    if not ordenes.vista_orden().valida:
        return Indicacion(titulo, "Revisa en el panel qué falta para poder confirmar la orden.")
    return Indicacion(titulo, descripcion)


def indicar_partida(guia, estado, eventos, ordenes, red, panel):
    if estado.motivo_cierre is not None:
        return Indicacion("Fin de partida", "El Registro conserva las órdenes y la causa del resultado.")
    if red == "GE" and panel == "ruta":
        return Indicacion(
            "Consulta de rutas en GE",
            "Marca dos puntos en el mapa. Usa Preparar a pie o Preparar moto para llevar la ruta a Órdenes.",
        )
    if red == "GE" and panel == "principal" and ordenes.reparando:
        if ordenes.reparaciones.puente is None:
            return Indicacion("Reparación de puentes", "Los cruces en moto desgastan los puentes.")
        return Indicacion(
            "Reparación de puentes",
            "El tramo dorado indica el puente seleccionado. Puedes seguir el avance en el panel y en el mapa.",
        )
    mirador = next((torre for torre in estado.torres if torre["vertice"] == "Mirador"), None)
    if mirador is None or (guia == "puente_y_vuelo" and "P1" not in estado.puentes):
        guia = None
    tipos = {evento["tipo"] for evento in eventos} if guia is not None else set()
    if guia == "primer_envio" and "COMPRA" in tipos and "INCORPORACION" in tipos:
        return Indicacion(
            "Observa la defensa",
            "Abre Laberinto · GM para ver el convoy. En Registro, activa Mostrar también ataques.",
        )
    if guia == "puente_y_vuelo" and estado.usos_helicoptero < ordenes.motor.transporte.helicoptero["usos"]:
        return Indicacion(
            "Sigue el vuelo",
            "Observa el helicóptero en GE. Abre Registro para ver cada desembarco y el reparto.",
        )
    if red == "GM":
        return Indicacion("El convoy avanza en GM", "Vuelve a Elevado · GE y abre Órdenes para desplegar la defensa.")
    if panel != "principal":
        return Indicacion("Explora el escenario", "Vuelve a Órdenes cuando quieras comprar o mover soldados.")
    if guia == "primer_envio":
        if "COMPRA" not in tipos:
            return Indicacion("Compra tu primer refuerzo", "Selecciona Infantería y pulsa Comprar en la tienda.", "comprar")
        if any(viaje["medio"] == "pie" for viaje in estado.traslados):
            return Indicacion("Refuerzo en camino", "Mira el icono de soldado mientras camina hacia Mirador.")
        return _indicar_envio(
            ordenes, 1, "pie", "Lleva un soldado a la torre",
            "Pulsa Enviar soldados. Al llegar, el refuerzo ocupará una plaza y defenderá el laberinto.",
        )
    if guia == "puente_y_vuelo":
        if "PUENTE_CAIDO" not in tipos:
            if any(viaje["medio"] == "moto" for viaje in estado.traslados):
                return Indicacion("Moto cruzando P1", "El puente perderá resistencia al terminar el cruce.")
            return _indicar_envio(
                ordenes, 2, "moto", "Cruza P1 en moto",
                "Pulsa Enviar soldados. Los dos cruzarán juntos y P1 perderá su único punto de resistencia.",
            )
        if "PUENTE_REABIERTO" not in tipos:
            if estado.reparaciones:
                return Indicacion("Reparación en marcha", "El contador del puente indica cuándo volverá a abrir.")
            if mirador["ocupados"] < mirador["capacidad"]:
                if any(viaje["medio"] == "pie" for viaje in estado.traslados):
                    return Indicacion("Soldado por el desvío", "Sigue el paso por Cruce y el giro hacia Mirador.")
                return _indicar_envio(
                    ordenes, 1, "pie", "P1 cayó · Usa el desvío",
                    "Pulsa Enviar soldados para que el tercero camine por Cruce y llene Mirador.",
                )
            return Indicacion(
                "Reconstruye P1",
                "Abre Reparar, elige Base, marca dos soldados y pulsa Confirmar reparación.",
            )
        if len(estado.soldados_en_base) < 4:
            return Indicacion(
                "Completa el grupo de vuelo", "Compra infantería hasta reunir cuatro soldados en Base.", "comprar",
            )
        return _indicar_envio(
            ordenes, 4, "helicoptero", "Envía un vuelo a Mirador",
            "Pulsa Enviar soldados. Con Mirador lleno, verás el reparto hacia Vigía y el regreso a Base.",
        )
    return Indicacion("Tu objetivo", OBJETIVO)
