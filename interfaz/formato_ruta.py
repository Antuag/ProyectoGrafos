def formatear_resultado(resultado, titulo=None):
    """Convierte un ResultadoRuta en texto para consola o interfaz."""
    encabezado = f"{titulo}\n" if titulo else ""

    if not resultado.ruta:
        return encabezado + "Sin ruta disponible"

    lineas = [
        f"Ruta: {' -> '.join(resultado.ruta)}",
        f"Tiempo de viaje: {resultado.tiempo:.2f} s",
    ]

    if resultado.peligro > 0:
        lineas.append(f"Peligro acumulado: {resultado.peligro:.2f}")

    if abs(resultado.costo - resultado.tiempo) > 1e-9:
        lineas.append(f"Costo con peligro: {resultado.costo:.2f}")

    for tramo in resultado.tramos:
        if tramo.tipo != "puente":
            continue

        estado = "habilitado" if tramo.habilitada else "destruido"
        if (
            tramo.resistencia_actual is not None
            and tramo.resistencia_maxima is not None
        ):
            resistencia = (
                f" ({tramo.resistencia_actual}/{tramo.resistencia_maxima})"
            )
        else:
            resistencia = ""

        lineas.append(f"Puente {tramo.id_arista}: {estado}{resistencia}")

    return encabezado + "\n".join(lineas)


def formatear_rutas_por_medio(resultados):
    """Formatea el diccionario que devuelve ServicioRutas.rutas_por_medio."""
    partes = []

    for medio, resultado in resultados.items():
        partes.append(formatear_resultado(resultado, f"Ruta {medio.upper()}"))

    return "\n\n".join(partes)


def formatear_estado_puentes(estado):
    """Formatea el diccionario que devuelve ServicioRutas.estado_puentes."""
    if not estado:
        return "No hay puentes registrados"

    lineas = []

    for id_arista, puente in estado.items():
        estado_texto = "habilitado" if puente.habilitada else "destruido"
        lineas.append(
            f"{id_arista}: {estado_texto} "
            f"({puente.resistencia_actual}/{puente.resistencia_maxima})"
        )

    return "\n".join(lineas)


def mostrar_resultado(resultado, titulo=None):
    """Imprime un resultado en consola."""
    print(formatear_resultado(resultado, titulo))
