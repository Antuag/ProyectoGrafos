import json
from contextlib import redirect_stdout
from io import StringIO

from modelo.catalogo import MAQUINAS, SOLDADOS
from modelo.grafos import Grafo
from modelo.numeros import no_negativo, positivo
from servicios.rutas import ServicioRutas


def leer_filas(bloque, nombre, red, obligatorios):
    # Check the JSON structure first so errors can identify the affected row.
    filas = bloque.get(nombre)
    if not isinstance(filas, list):
        raise ValueError(f"{red}: '{nombre}' debe ser una lista.")
    for numero, fila in enumerate(filas, start=1):
        lugar = f"{red} / {nombre} / fila {numero}"
        if not isinstance(fila, dict):
            raise ValueError(f"{lugar}: se esperaba un objeto JSON.")
        for campo in obligatorios:
            if campo not in fila:
                raise ValueError(f"{lugar}: falta '{campo}'.")
        for campo in ("id", "origen", "destino"):
            if campo in fila and not isinstance(fila[campo], str):
                raise ValueError(f"{lugar}: '{campo}' debe ser texto.")
    return filas


def construir_grafo(datos, red):
    bloque = datos.get(red)
    if not isinstance(bloque, dict):
        raise ValueError(f"Falta el objeto {red} o tiene un formato incorrecto.")

    grafo = Grafo(red)
    posiciones = leer_filas(bloque, "posiciones", red, ("id", "x", "y", "tipo"))
    for p in posiciones:
        # Grafo prints a reason and returns False. Capture the same message
        # so the console and the window can report it.
        mensaje = StringIO()
        with redirect_stdout(mensaje):
            valido = grafo.agregar_vertice(
                p["id"], p["x"], p["y"], p["tipo"], p.get("radio"), p.get("altura", 0)
            )
        if not valido:
            raise ValueError(f"{red}, posición {p['id']}: {mensaje.getvalue().strip()}")

    campos = ["id", "origen", "destino"]
    if red == "GE":
        campos.extend(["tipo", "tiempos"])
    else:
        campos.extend(["longitud", "velocidad"])

    for c in leer_filas(bloque, "conexiones", red, campos):
        mensaje = StringIO()
        with redirect_stdout(mensaje):
            if red == "GE":
                valido = grafo.agregar_arista(
                    c["id"],
                    c["origen"],
                    c["destino"],
                    c["tipo"],
                    c["tiempos"],
                    c.get("resistencia_maxima"),
                    c.get("resistencia_actual"),
                )
            else:
                valido = grafo.agregar_corredor(
                    c["id"], c["origen"], c["destino"], c["longitud"], c["velocidad"]
                )
        if not valido:
            raise ValueError(f"{red}, conexión {c['id']}: {mensaje.getvalue().strip()}")
    return grafo


def buscar_posicion_unica(grafo, tipo):
    encontrados = []
    for nombre, posicion in grafo.posiciones.items():
        if posicion["tipo"] == tipo:
            encontrados.append(nombre)
    if len(encontrados) != 1:
        raise ValueError(
            f"{grafo.red}: se requiere exactamente una posición de tipo {tipo}."
        )
    return encontrados[0]


def _leer_json(ruta):
    try:
        with open(ruta, encoding="utf-8-sig") as archivo:
            datos = json.load(archivo)
    except json.JSONDecodeError as error:
        raise ValueError(
            f"JSON inválido en línea {error.lineno}, columna {error.colno}."
        ) from error
    except UnicodeDecodeError as error:
        raise ValueError("El archivo debe estar guardado en UTF-8.") from error
    if not isinstance(datos, dict):
        raise ValueError("El escenario debe ser un objeto con GE y GM.")
    return datos


def _construir_mapas(datos):
    ge = construir_grafo(datos, "GE")
    gm = construir_grafo(datos, "GM")
    buscar_posicion_unica(ge, "base")
    entrada = buscar_posicion_unica(gm, "entrada")
    salida = buscar_posicion_unica(gm, "salida")

    # Before starting, find the quickest route without adding a danger penalty.
    resultado = ServicioRutas(gm).camino_minimo(entrada, salida, "convoy")
    if not resultado.hay_ruta:
        raise ValueError(f"GM: no existe ruta entre {entrada} y {salida}.")
    return ge, gm, resultado


def cargar_mapas(ruta):
    """Load only the graphs and the initial route."""
    return _construir_mapas(_leer_json(ruta))


def _validar_objeto(valor, campo):
    if not isinstance(valor, dict):
        raise ValueError(f"{campo} debe ser un objeto JSON.")
    return valor


def _validar_entero(valor, campo, minimo=0):
    if type(valor) is not int or valor < minimo:
        raise ValueError(f"{campo} debe ser un entero mayor o igual a {minimo}.")


def _validar_numero(valor, campo, permitir_cero=False):
    cumple = no_negativo if permitir_cero else positivo
    if not cumple(valor):
        minimo = "mayor o igual a 0" if permitir_cero else "mayor que 0"
        raise ValueError(f"{campo} debe ser un número finito {minimo}.")


def _leer_cantidades(datos, campo, catalogo):
    cantidades = _validar_objeto(datos.get(campo), campo)
    for tipo, cantidad in cantidades.items():
        if tipo not in catalogo:
            raise ValueError(f"{campo}.{tipo} es un tipo desconocido.")
        _validar_entero(cantidad, f"{campo}.{tipo}")
    return {tipo: cantidades.get(tipo, 0) for tipo in catalogo}


def cargar_escenario(ruta):
    """Load the graphs and all the data needed to start a match."""
    datos = _leer_json(ruta)
    ge, gm, ruta_inicial = _construir_mapas(datos)
    soldados = _leer_cantidades(datos, "soldados_iniciales", SOLDADOS)
    convoy = _leer_cantidades(datos, "convoy", MAQUINAS)
    if sum(convoy.values()) == 0:
        raise ValueError("convoy debe tener al menos una máquina.")

    configuracion = _validar_objeto(datos.get("configuracion"), "configuracion")
    for campo in ("presupuesto_inicial", "alpha", "beta"):
        _validar_numero(configuracion.get(campo), f"configuracion.{campo}", permitir_cero=True)
    _validar_entero(configuracion.get("max_torres"), "configuracion.max_torres", minimo=1)
    _validar_numero(configuracion.get("tiempo_referencia"), "configuracion.tiempo_referencia")

    campo = "configuracion.helicoptero"
    helicoptero = _validar_objeto(configuracion.get("helicoptero"), campo)
    _validar_numero(helicoptero.get("velocidad"), f"{campo}.velocidad")
    _validar_numero(helicoptero.get("costo"), f"{campo}.costo", permitir_cero=True)
    _validar_entero(helicoptero.get("usos"), f"{campo}.usos")

    for conexion in datos["GE"]["conexiones"]:
        if conexion["tipo"] == "puente":
            id_puente = conexion["id"]
            campo = f"GE.{id_puente}.reparacion"
            reparacion = _validar_objeto(conexion.get("reparacion"), campo)
            _validar_numero(reparacion.get("duracion"), f"{campo}.duracion")
            _validar_entero(reparacion.get("personas"), f"{campo}.personas", minimo=1)
            ge.conexiones[id_puente]["reparacion"] = reparacion

    guia = datos.get("guia")
    if guia not in (None, "primer_envio", "puente_y_vuelo"):
        raise ValueError("guia debe ser primer_envio o puente_y_vuelo.")

    return {
        "ge": ge,
        "gm": gm,
        "ruta_inicial": ruta_inicial,
        "soldados_iniciales": soldados,
        "convoy": convoy,
        "configuracion": configuracion,
        "guia": guia,
    }
