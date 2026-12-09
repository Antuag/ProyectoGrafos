from math import hypot
from pathlib import Path
from tkinter import Tk, filedialog, messagebox

import pygame

from interfaz import TITULO_JUEGO
from interfaz.componentes import (
    DistribucionVisor, TAMANO_INICIAL, ajustar_lineas, boton,
    lienzo_para, posicion_en_lienzo, presentar, texto, vertice_en_clic,
)
from interfaz.formato_ruta import formatear_resultado
from interfaz.guia_partida import Indicacion, indicar_partida, presentar_escenario
from interfaz.menu_inicio import CARPETA_ESCENARIOS, MenuInicio
from interfaz.ordenes_ge import OrdenesGE
from interfaz.paisaje import crear_paisaje
from interfaz.recursos_mapa import GROSOR_PUENTE, RecursosMapa
from interfaz.registro import RegistroPartida
from interfaz.unidades_mapa import MediosTraslado
from modelo.cargador import buscar_posicion_unica, cargar_escenario
from simulacion.escenario import crear_motor, planificar_escenario


def abrir_escenario(ruta, padre=None):
    nombre = Path(ruta).name
    try:
        return nombre, cargar_escenario(ruta)
    except ValueError as error:
        messagebox.showerror("Revisa el escenario", str(error), parent=padre)
    except OSError:
        messagebox.showerror(
            "Revisa el escenario",
            f"No se pudo leer {nombre}. Comprueba que el archivo siga disponible.",
            parent=padre,
        )
    return None


def elegir_archivo():
    # El selector devuelve la ruta elegida o una cadena vacía si se cancela.
    raiz = Tk()
    raiz.withdraw()
    try:
        ruta = filedialog.askopenfilename(
            parent=raiz,
            title="Abrir escenario",
            initialdir=str(CARPETA_ESCENARIOS),
            filetypes=[("Escenario JSON", "*.json")],
        )
        if ruta:
            return abrir_escenario(ruta, raiz)
    finally:
        raiz.destroy()
    return None


def encuadre_mapas(ge, gm, area):
    posiciones = list(ge.posiciones.values()) + list(gm.posiciones.values())
    xs = [p["x"] for p in posiciones]
    ys = [p["y"] for p in posiciones]
    ancho = max(xs) - min(xs)
    alto = max(ys) - min(ys)
    centro_x = min(xs) + ancho / 2
    centro_y = min(ys) + alto / 2
    margen = min(84, max(55, round(min(area.size) * 0.13)))
    escala = min(
        (area.width - 2 * margen) / max(ancho, 1),
        (area.height - 2 * margen) / max(alto, 1),
    )
    return centro_x, centro_y, escala


def punto_en_pantalla(x, y, area, encuadre):
    centro_x, centro_y, escala = encuadre
    return (
        round(area.centerx + (x - centro_x) * escala),
        round(area.centery + (y - centro_y) * escala),
    )


def centros_en_pantalla(ge, gm, area, encuadre=None):
    if encuadre is None:
        encuadre = encuadre_mapas(ge, gm, area)
    centros_por_red = {"GE": {}, "GM": {}}
    for grafo in (ge, gm):
        for nombre, p in grafo.posiciones.items():
            centros_por_red[grafo.red][nombre] = punto_en_pantalla(
                p["x"], p["y"], area, encuadre
            )
    return centros_por_red


def preparar_mapas(ge, gm, area, recursos):
    encuadre = encuadre_mapas(ge, gm, area)
    centros = centros_en_pantalla(ge, gm, area, encuadre)
    recursos.puentes.clear()
    paisajes = {
        "GE": crear_paisaje(ge, centros["GE"], area, recursos.pasto),
        "GM": crear_paisaje(gm, centros["GM"], area, recursos.suelo),
    }
    return encuadre, centros, paisajes


def etiqueta_mapa(pantalla, fuente, frase, posicion, color="#24453D"):
    imagen = fuente.render(frase, True, color)
    zona = imagen.get_rect(midbottom=posicion)
    pygame.draw.rect(pantalla, "#FDFAEB", zona.inflate(7, 3), border_radius=5)
    pantalla.blit(imagen, zona)


def dibujar_conteo_base(pantalla, fuente, centro, cantidad):
    x, y = centro
    etiqueta_mapa(pantalla, fuente, f"{cantidad} en base", (x, y - 25))


def dibujar_mapa(
    pantalla, fuente, grafo, centros, elegido, aristas_ruta, recursos,
    torres=(), cubiertos=(), aristas_moto=(), destinos_disponibles=(), aristas_reparacion=(),
):
    # Draw each connection once. In GM, highlight the segments Dijkstra selected.
    tramos_ruta = set(aristas_ruta)
    for nombre, c in grafo.conexiones.items():
        origen, destino = centros[c["origen"]], centros[c["destino"]]
        es_puente = c["tipo"] == "puente"
        puente = recursos.imagen_puente(origen, destino, c["habilitada"]) if es_puente else None
        if nombre in cubiertos:
            pygame.draw.line(pantalla, "#E9B46A", origen, destino, 9)
        if nombre in aristas_reparacion:
            pygame.draw.line(pantalla, "#D69A38", origen, destino, GROSOR_PUENTE + 6)
        if nombre in aristas_moto:
            ancho = GROSOR_PUENTE + 8 if puente is not None else 9
            pygame.draw.line(pantalla, "#356CAA", origen, destino, ancho)
        color = "#A67531" if es_puente else "#93A6A1"
        if nombre in tramos_ruta:
            color = "#2B806A"
        elif nombre in aristas_moto:
            color = "#356CAA"
        if not c["habilitada"]:
            color = "#AB4651"
        if puente is None and (
            nombre in tramos_ruta or nombre in aristas_moto or not c["habilitada"]
            or (grafo.red == "GE" and es_puente)
        ):
            pygame.draw.line(pantalla, color, origen, destino, 4)
        if es_puente:
            centro_x = (origen[0] + destino[0]) // 2
            centro_y = (origen[1] + destino[1]) // 2
            if puente is not None:
                if nombre in tramos_ruta and c["habilitada"]:
                    pygame.draw.line(pantalla, color, origen, destino, GROSOR_PUENTE + 4)
                pantalla.blit(puente, puente.get_rect(center=(centro_x, centro_y)))
            etiqueta = nombre if c["habilitada"] else f"{nombre} cerrado"
            etiqueta_mapa(pantalla, fuente, etiqueta, (centro_x, centro_y - 28), color)
    for nombre, centro in centros.items():
        tipo = "torre" if nombre in torres else grafo.posiciones[nombre]["tipo"]
        grande = tipo in ("base", "torre")
        radio = 25 if grande else 20
        if nombre in destinos_disponibles:
            pygame.draw.circle(pantalla, "#F1F7D7", centro, radio + 5, width=4)
            pygame.draw.circle(pantalla, "#1E654B", centro, radio + 4, width=3)
        if nombre == elegido:
            pygame.draw.circle(pantalla, "#FFF2BD", centro, radio + 1, width=5)
            pygame.draw.circle(pantalla, "#B9761F", centro, radio, width=3)
        if not recursos.dibujar_sprite(pantalla, tipo, centro):
            if grande:
                marca = pygame.Rect(0, 0, 20, 20)
                marca.center = centro
                color = "#5B478A" if tipo == "torre" else "#28584D"
                pygame.draw.rect(pantalla, color, marca, border_radius=3)
            else:
                color = "#A67531" if tipo == "candidato" else "#28584D"
                pygame.draw.circle(pantalla, color, centro, 10)
        altura_etiqueta = 47 if grafo.red == "GE" else 42
        etiqueta_mapa(pantalla, fuente, nombre, (centro[0], centro[1] + altura_etiqueta))


def detalles(grafo, elegido, ruta, plan, fuente, ancho):
    p = grafo.posiciones[elegido]
    lineas = [elegido]
    if elegido.casefold() != p["tipo"].casefold():
        lineas.append(p["tipo"].capitalize())
    lineas.append(f"Coordenadas: ({p['x']}, {p['y']})")
    if p["tipo"] == "candidato":
        lineas.append(f"Radio: {p['radio']}   Altura: {p['altura']}")
        for torre in plan.torres:
            if torre.vertice == elegido:
                lineas.extend([
                    f"Torre propuesta · Puntos: {torre.puntuacion:.2f}",
                    f"Acceso por árbol: {torre.acceso:g} s",
                    "Cobertura nueva: " + ", ".join(torre.corredores),
                ])
                break
    lineas.append(f"Cobertura total: {plan.longitud_cubierta:g} unidades")
    if grafo.red == "GE":
        lineas.append(f"Árbol a pie: {len(plan.arbol)} aristas en verde")
    else:
        lineas.append("En dorado: corredores vigilados")
    lineas.extend(["", "Conexiones"])
    vecinos = grafo.obtener_vecinos(elegido)
    if not vecinos:
        lineas.append("Sin vecinos")
    for vecino, id_arista in vecinos.items():
        c = grafo.conexiones[id_arista]
        lineas.append(f"{vecino} · {c['tipo'].capitalize()} {id_arista}")
        if c["habilitada"]:
            tiempos = []
            for medio, tiempo in c["tiempos"].items():
                nombre = "A pie" if medio == "pie" else medio.capitalize()
                tiempos.append(f"{nombre} {tiempo:g} s")
            lineas.append("   " + " · ".join(tiempos))
        else:
            lineas.append("   Cerrada")
        if c["tipo"] == "puente":
            lineas.append(
                f"   Resistencia: {c['resistencia_actual']} / {c['resistencia_maxima']}"
            )
            if "reparacion" in c:
                reparacion = c["reparacion"]
                lineas.append(
                    f"   Reparación: {reparacion['duracion']:g} s, {reparacion['personas']} personas"
                )
        lineas.append("")
    if grafo.red == "GM":
        lineas.extend(
            ["", "Ruta inicial", " → ".join(ruta.ruta), f"Tiempo: {ruta.tiempo:g} s"]
        )
    return [parte for linea in lineas for parte in ajustar_lineas(linea, fuente, ancho)]


def preparar_iconos(recursos):
    # Reutilizamos el dibujo del mapa y lo reducimos una sola vez al abrir el visor.
    iconos = {}
    for tipo in ("base", "torre", "entrada", "salida", "infanteria", "francotirador",
                 "artillero", "tanque", "camion", "robot"):
        lienzo = pygame.Surface((160, 160), pygame.SRCALPHA)
        if recursos.dibujar_sprite(lienzo, tipo, (80, 80)):
            zona = lienzo.get_bounding_rect()
            if zona.width and zona.height:
                medida = zona.fit(pygame.Rect(0, 0, 30, 20)).size
                iconos[tipo] = pygame.transform.scale(lienzo.subsurface(zona), medida)
    return iconos


def dibujar_indicacion(pantalla, fuente, negrita, rect, indicacion, retrato=None):
    pygame.draw.rect(pantalla, "#EEF5E8", rect, border_radius=9)
    x = rect.x + 12
    if retrato is not None:
        marco = pygame.Rect(x, rect.y + 4, 52, rect.height - 8)
        pygame.draw.rect(pantalla, "#385042", marco, border_radius=6)
        pantalla.blit(retrato, retrato.get_rect(midbottom=(marco.centerx, marco.bottom)))
        x = marco.right + 12
    texto(pantalla, negrita, indicacion.titulo, (x, rect.y + 3))
    for i, linea in enumerate(ajustar_lineas(indicacion.texto, fuente, rect.right - x - 12)):
        texto(pantalla, fuente, linea, (x, rect.y + 23 + i * 16))


def dibujar_vista_previa(
    pantalla, fuente, area, panel, grafo, centros, elegido, ruta, plan,
    scroll, recursos, paisaje, base, soldados_iniciales,
):
    pygame.draw.rect(pantalla, "white", area, border_radius=12)
    pygame.draw.rect(pantalla, "white", panel, border_radius=12)
    pantalla.set_clip(area)
    pantalla.blit(paisaje, area.topleft)
    if grafo.red == "GE":
        torres = {torre.vertice for torre in plan.torres}
        dibujar_mapa(pantalla, fuente, grafo, centros, elegido, plan.aristas_arbol, recursos, torres)
        dibujar_conteo_base(pantalla, fuente, centros[base], soldados_iniciales)
    else:
        aristas_ruta = [tramo.id_arista for tramo in ruta.tramos]
        dibujar_mapa(
            pantalla, fuente, grafo, centros, elegido, aristas_ruta, recursos,
            cubiertos=plan.corredores_cubiertos,
        )
    pantalla.set_clip(panel)
    lineas = detalles(grafo, elegido, ruta, plan, fuente, panel.width - 30)
    visibles = (panel.height - 30) // 24
    for i, linea in enumerate(lineas[scroll : scroll + visibles]):
        y = panel.y + 15 + i * 24
        if linea in (elegido, "Conexiones", "Ruta inicial"):
            pygame.draw.rect(pantalla, "#E4EBD9", (panel.x + 8, y - 2, panel.width - 16, 23))
        texto(pantalla, fuente, linea, (panel.x + 15, y))
    pantalla.set_clip(None)


def dibujar_unidades_ge(pantalla, fuente, area, centros, encuadre, estado, ordenes, medios, recursos):
    base = ordenes.motor.transporte.base
    tipos = {soldado.id: soldado.tipo for soldado in ordenes.motor.soldados}
    dibujar_conteo_base(pantalla, fuente, centros[base], len(estado.soldados_en_base))
    soldado = medios.soldado_en_base(estado.soldados_en_base)
    if soldado is not None:
        x, y = centros[base]
        dibujar_soldado(pantalla, recursos, tipos[soldado], (x - 39, y + 3))
    for torre in estado.torres:
        x, y = centros[torre["vertice"]]
        etiqueta_mapa(pantalla, fuente, f"{torre['ocupados']}/{torre['capacidad']}", (x, y - 25))
        soldado = medios.soldado_en_torre(torre["soldados"])
        if soldado is not None:
            dibujar_soldado(pantalla, recursos, tipos[soldado], (x - 39, y + 3))
    for vertice, (cantidad, direccion) in estado.motos_en_destino.items():
        x, y = centros[vertice]
        recursos.dibujar_sprite(pantalla, "moto", (x + 40, y + 7), direccion)
        if cantidad > 1:
            etiqueta_mapa(pantalla, fuente, f"×{cantidad}", (x + 50, y - 3))

    marcas = {"pie": "P", "moto": "M", "helicoptero": "H"}
    for viaje in estado.traslados:
        centro = punto_en_pantalla(viaje["x"], viaje["y"], area, encuadre)
        medio = viaje["medio"]
        direccion = viaje["direccion"]
        if medio == "pie":
            dibujado = dibujar_soldado(pantalla, recursos, tipos[viaje["soldados"][0]], centro, direccion)
        else:
            dibujado = recursos.dibujar_sprite(pantalla, medio, centro, direccion)
        if not dibujado:
            pygame.draw.circle(pantalla, "#214F80", centro, 11)
            texto(pantalla, fuente, marcas[medio], (centro[0] - 5, centro[1] - 10), "white")
        if viaje["espera"]:
            etiqueta_mapa(pantalla, fuente, "En espera", (centro[0], centro[1] - 17), "#91652C")
        elif len(viaje["soldados"]) > 1:
            etiqueta_mapa(pantalla, fuente, f"×{len(viaje['soldados'])}", (centro[0] + 17, centro[1] - 6))
    for reparacion in estado.reparaciones:
        centro = punto_en_pantalla(reparacion["x"], reparacion["y"], area, encuadre)
        etiqueta_mapa(pantalla, fuente, f"{reparacion['restante']:.1f} s", (centro[0], centro[1] + 26))


def dibujar_soldado(pantalla, recursos, tipo, centro, direccion=None):
    return recursos.dibujar_sprite(pantalla, tipo, centro, direccion) or recursos.dibujar_sprite(
        pantalla, "soldado", centro, direccion,
    )


def dibujar_convoy(pantalla, fuente, centro, centros, estado, recursos):
    convoy = estado.convoy
    origen = centros.get(convoy["origen_actual"])
    destino = centros.get(convoy["destino_actual"])
    dx, dy = (1, 0) if origen is None or destino is None else (
        destino[0] - origen[0], destino[1] - origen[1],
    )
    largo = hypot(dx, dy) or 1
    tipos = list(dict.fromkeys(maquina["tipo"] for maquina in estado.maquinas if maquina["viva"]))
    for i, tipo in enumerate(tipos):
        desplazamiento = ((len(tipos) - 1) / 2 - i) * 35
        punto = (
            round(centro[0] + dx / largo * desplazamiento),
            round(centro[1] + dy / largo * desplazamiento),
        )
        nombre = "robot" if tipo == "soldado_robot" else tipo
        if not recursos.dibujar_sprite(pantalla, nombre, punto, (dx, dy)):
            if not recursos.dibujar_sprite(pantalla, "convoy", punto, (dx, dy)):
                pygame.draw.circle(pantalla, "white", punto, 9)
                pygame.draw.circle(pantalla, "#B45134", punto, 7)
    if convoy["maquinas_vivas"] > 1:
        etiqueta_mapa(pantalla, fuente, f'{convoy["maquinas_vivas"]} en convoy', (centro[0], centro[1] - 24))


def dibujar_partida(
    pantalla, fuente, titulo, area, grafo, centros, encuadre, estado, ordenes,
    rutas_ge, recursos, paisaje, panel_actual, medios,
):
    nombre = "Red elevada · Tus órdenes" if grafo.red == "GE" else "Laberinto · Avance del convoy"
    texto(pantalla, titulo, nombre, (24, 17), "white")
    pygame.draw.rect(pantalla, "white", area, border_radius=12)
    pantalla.set_clip(area)
    pantalla.blit(paisaje, area.topleft)
    if grafo.red == "GE":
        torres = {torre["vertice"] for torre in estado.torres}
        pie = rutas_ge.get("pie")
        moto = rutas_ge.get("moto")
        aristas_pie = [tramo.id_arista for tramo in pie.tramos] if pie else []
        aristas_moto = [tramo.id_arista for tramo in moto.tramos] if moto else []
        aristas_reparacion = ()
        destinos = ()
        elegido = None
        if panel_actual == "ruta":
            elegido = ordenes.destino_ruta or ordenes.origen_ruta
            if ordenes.modo_ruta == "origen":
                elegido = ordenes.origen_ruta
        if panel_actual == "principal" and ordenes.reparando:
            reparacion = ordenes.reparaciones
            reparacion.actualizar()
            if reparacion.puente is not None:
                elegido = reparacion.origen
                aristas_reparacion = (reparacion.puente,)
        elif panel_actual == "principal":
            elegido = ordenes.origen if ordenes.modo == "origen" else ordenes.destino
            vista = ordenes.vista_orden()
            destinos = ordenes.destinos_disponibles()
            if vista.valida:
                if ordenes.medio == "pie":
                    aristas_pie = vista.aristas
                elif ordenes.medio == "moto":
                    aristas_moto = vista.aristas
                else:
                    pygame.draw.line(
                        pantalla, "#356CAA", centros[ordenes.origen], centros[ordenes.destino], 4,
                    )
        dibujar_mapa(
            pantalla, fuente, grafo, centros, elegido, aristas_pie, recursos,
            torres, aristas_moto=aristas_moto, destinos_disponibles=destinos,
            aristas_reparacion=aristas_reparacion,
        )
        dibujar_unidades_ge(
            pantalla, fuente, area, centros, encuadre, estado, ordenes, medios, recursos,
        )
        pantalla.set_clip(None)
        return

    convoy = estado.convoy
    ruta = convoy["ruta_elegida"]
    aristas_ruta = ruta["aristas"] if ruta is not None else []
    dibujar_mapa(pantalla, fuente, grafo, centros, None, aristas_ruta, recursos)
    if convoy["maquinas_vivas"] > 0:
        centro = punto_en_pantalla(convoy["x"], convoy["y"], area, encuadre)
        dibujar_convoy(pantalla, fuente, centro, centros, estado, recursos)
    pantalla.set_clip(None)


def lineas_consulta(red, estado, rutas_ge):
    if red == "GE":
        if not rutas_ge:
            return []
        lineas = []
        for medio, nombre in (("pie", "A pie · verde en el mapa"), ("moto", "Moto · azul en el mapa")):
            resultado = rutas_ge[medio]
            lineas.extend(formatear_resultado(resultado, nombre).splitlines())
            lineas.append("")
        return lineas

    ruta = estado.convoy["ruta_elegida"]
    if ruta is None:
        return ["El convoy todavía no tiene una ruta elegida."]
    return [
        "Ruta elegida por el convoy",
        " → ".join(ruta["vertices"]),
        f"Tiempo estimado: {ruta['tiempo']:g} s",
        f"Costo: {ruta['costo']:g} · Peligro: {ruta['peligro']:g}",
        ruta["explicacion"],
        "",
        "Para mover soldados, abre Elevado · GE.",
    ]


ALTO_FILA_MAQUINA = 39


def filas_convoy(panel):
    return max(1, (panel.height - 132) // ALTO_FILA_MAQUINA)


def dibujar_filas_convoy(pantalla, fuente, panel, maquinas, scroll, iconos):
    x = panel.x + 16
    ancho = panel.width - 32
    nombres = {"camion": "Camión", "tanque": "Tanque", "soldado_robot": "Robot"}
    texto(pantalla, fuente, "Máquinas del convoy", (x, panel.y + 68))
    visibles = filas_convoy(panel)
    for i, maquina in enumerate(maquinas[scroll:scroll + visibles]):
        y = panel.y + 96 + i * ALTO_FILA_MAQUINA
        viva = maquina["viva"]
        fondo = "#EDF0E4" if viva else "#E3E3E0"
        pygame.draw.rect(pantalla, fondo, (x, y, ancho, 35), border_radius=4)
        tipo = maquina["tipo"]
        icono = iconos.get("robot" if tipo == "soldado_robot" else tipo)
        if icono is not None:
            pantalla.blit(icono, icono.get_rect(center=(x + 20, y + 17)))
        nombre = nombres.get(tipo, tipo)
        texto(pantalla, fuente, f"{maquina['id']} · {nombre}", (x + 42, y + 5))
        actual, maximo = maquina["hp_actual"], maquina["hp_maximo"]
        vida = f"{actual:g}/{maximo:g} HP" if viva else "Destruida"
        rotulo = fuente.render(vida, True, "#33463A")
        pantalla.blit(rotulo, rotulo.get_rect(topright=(x + ancho - 8, y + 2)))
        barra = pygame.Rect(x + ancho // 2, y + 24, ancho // 2 - 8, 6)
        pygame.draw.rect(pantalla, "#CBD1C6", barra)
        proporcion = max(0, min(1, actual / maximo)) if maximo else 0
        relleno = barra.copy()
        relleno.width = round(barra.width * proporcion)
        pygame.draw.rect(pantalla, "#43785B" if proporcion > 0.3 else "#AE6636", relleno)
    if len(maquinas) > visibles:
        texto(pantalla, fuente, "Rueda para recorrer", (x, panel.bottom - 25))


def dibujar_panel_partida(
    pantalla, fuente, panel, red, estado, ordenes, panel_actual, filtro, solo_operaciones,
    lineas, scroll, visibles, sugerencia, iconos, registro, rutas_ge,
):
    pygame.draw.rect(pantalla, "white", panel, border_radius=12)
    pantalla.set_clip(panel)
    x, y = panel.x + 16, panel.y
    disponible = estado.presupuesto["disponible"]
    reservado = estado.presupuesto["reservado"]
    vivas = estado.convoy["maquinas_vivas"]
    totales = estado.convoy["maquinas_totales"]
    texto(pantalla, fuente, f"Tiempo: {estado.tiempo:.1f} s · Saldo: {disponible:g}", (x, y + 8))
    texto(pantalla, fuente, f"Reservado: {reservado:g} · Convoy: {vivas}/{totales} vivas", (x, y + 29))

    if panel_actual == "principal" and red == "GE":
        ordenes.dibujar(pantalla, fuente, sugerencia)
    elif panel_actual == "principal" and red == "GM":
        dibujar_filas_convoy(pantalla, fuente, panel, estado.maquinas, scroll, iconos)
    elif panel_actual == "registro":
        registro.actualizar(ordenes, solo_operaciones, fuente, panel.width - 32)
        registro.dibujar(pantalla, fuente, panel, filtro, solo_operaciones)
    elif red == "GE":
        ordenes.dibujar_consulta(pantalla, fuente, rutas_ge, lineas, scroll)
    else:
        if len(lineas) > visibles:
            texto(pantalla, fuente, "Rueda para recorrer", (x, panel.bottom - 25))
        for i, linea in enumerate(lineas[scroll : scroll + visibles]):
            texto(pantalla, fuente, linea, (x, y + 120 + i * 22))
    pantalla.set_clip(None)


def dibujar_pausa(pantalla, fuente, titulo, cuadro, continuar, volver):
    texto(pantalla, titulo, "Pausa", (cuadro.x + 25, cuadro.y + 25))
    texto(pantalla, fuente, "El convoy y los traslados están detenidos.", (cuadro.x + 25, cuadro.y + 77))
    boton(pantalla, fuente, continuar, "Continuar", True)
    boton(pantalla, fuente, volver, "Volver al inicio", False)


def dibujar_resultado(pantalla, fuente, titulo, cuadro, volver, estado):
    causas = {
        "sin maquinas": "Se eliminaron todas las máquinas.",
        "en la salida": "Una máquina viva llegó a la salida.",
        "limite de tiempo": "Se alcanzó el límite de tiempo.",
    }
    causa = causas.get(estado.motivo_cierre, estado.motivo_cierre)
    x, y = cuadro.x + 25, cuadro.y
    texto(pantalla, titulo, "Fin de partida", (x, y + 25))
    texto(pantalla, fuente, estado.resultado or "Partida interrumpida", (x, y + 73))
    texto(pantalla, fuente, causa, (x, y + 98))
    texto(pantalla, fuente, f"Tiempo final: {estado.tiempo:.1f} s", (x, y + 123))
    boton(pantalla, fuente, volver, "Volver al inicio", True)


def abrir_visor():
    pygame.init()
    ventana = pygame.display.set_mode(TAMANO_INICIAL, pygame.RESIZABLE)
    pantalla = lienzo_para(ventana)
    velo = pygame.Surface(pantalla.get_size(), pygame.SRCALPHA)
    distribucion = DistribucionVisor(pantalla.get_size())
    recursos = RecursosMapa()
    iconos = preparar_iconos(recursos)
    menu = MenuInicio()
    menu.ajustar(pantalla.get_size())
    retrato = menu.retrato
    if retrato is not None:
        tamano = retrato.get_rect().fit(pygame.Rect(0, 0, 48, 46)).size
        retrato = pygame.transform.smoothscale(retrato, tamano)
    pygame.display.set_caption(TITULO_JUEGO)
    fuente = pygame.font.SysFont("segoeui", 17)
    negrita = pygame.font.SysFont("segoeui", 17, bold=True)
    titulo = pygame.font.SysFont("segoeui", 29, bold=True)
    reloj = pygame.time.Clock()

    pantalla_actual = "inicio"
    escenario = None
    ordenes = None
    tiempo_objetivo = 0.0
    scroll = 0
    abierta = True
    while abierta:
        segundos = reloj.tick(30) / 1000
        if pantalla_actual == "inicio":
            menu.actualizar()
        if pantalla_actual == "partida":
            tiempo_objetivo += segundos
            motor.ejecutar(hasta=tiempo_objetivo)
            estado = motor.snapshot()
            if motor.detenida:
                pantalla_actual = "resultado"
                panel_actual = "registro"
                scroll_panel = 0
                registro.volver_al_inicio()

        for evento in pygame.event.get():
            if evento.type == pygame.QUIT:
                abierta = False
                break
            if evento.type == pygame.VIDEORESIZE:
                if evento.size != ventana.get_size():
                    ventana = pygame.display.set_mode(evento.size, pygame.RESIZABLE)
                else:
                    ventana = pygame.display.get_surface()
                pantalla = lienzo_para(ventana)
                velo = pygame.Surface(pantalla.get_size(), pygame.SRCALPHA)
                distribucion = DistribucionVisor(pantalla.get_size())
                menu.ajustar(pantalla.get_size())
                if escenario is not None:
                    encuadre, centros_por_red, paisajes = preparar_mapas(
                        ge, gm, distribucion.area, recursos,
                    )
                if ordenes is not None:
                    ordenes.ajustar_panel(distribucion.panel)
                continue
            if evento.type == pygame.KEYDOWN and evento.key == pygame.K_ESCAPE:
                if pantalla_actual == "partida":
                    pantalla_actual = "pausa"
                elif pantalla_actual == "pausa":
                    pantalla_actual = "partida"
                continue

            clic = evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1
            rueda = evento.type == pygame.MOUSEWHEEL
            if clic or rueda:
                raton = evento.pos if clic else pygame.mouse.get_pos()
                pos = posicion_en_lienzo(raton, ventana, pantalla)
            nuevo = None
            if pantalla_actual == "inicio":
                if rueda and menu.panel.collidepoint(pos):
                    menu.desplazar(evento.y)
                if clic:
                    if menu.salir.collidepoint(pos):
                        abierta = False
                        break
                    ruta_elegida = menu.escenario_en(pos)
                    if ruta_elegida is not None:
                        nuevo = abrir_escenario(ruta_elegida)
                    elif menu.abrir.collidepoint(pos):
                        nuevo = elegir_archivo()
            elif pantalla_actual == "vista_previa" and clic and distribucion.abrir_otro.collidepoint(pos):
                nuevo = elegir_archivo()

            if nuevo is not None:
                nombre, escenario = nuevo
                ordenes = None
                ge = escenario["ge"]
                gm = escenario["gm"]
                ruta = escenario["ruta_inicial"]
                plan = planificar_escenario(escenario)
                grafo, red = ge, "GE"
                base = buscar_posicion_unica(ge, "base")
                elegido = base
                soldados_iniciales = sum(escenario["soldados_iniciales"].values())
                encuadre, centros_por_red, paisajes = preparar_mapas(
                    ge, gm, distribucion.area, recursos,
                )
                scroll = 0
                pantalla_actual = "vista_previa"
                continue

            if pantalla_actual == "vista_previa":
                if rueda and distribucion.panel.collidepoint(pos):
                    total_lineas = len(detalles(
                        grafo, elegido, ruta, plan, fuente, distribucion.panel.width - 30,
                    ))
                    scroll = max(0, min(scroll - evento.y, max(0, total_lineas - distribucion.lineas_previa)))
                if not clic:
                    continue
                if distribucion.volver.collidepoint(pos):
                    pantalla_actual = "inicio"
                elif distribucion.iniciar.collidepoint(pos):
                    motor = crear_motor(escenario, plan)
                    motor.iniciar()
                    estado = motor.snapshot()
                    ordenes = OrdenesGE(motor, distribucion.panel, iconos)
                    registro = RegistroPartida()
                    medios = MediosTraslado()
                    red_partida = "GE"
                    panel_actual = "principal" if not motor.detenida else "registro"
                    solo_operaciones = True
                    scroll_panel = 0
                    lineas_panel = []
                    tiempo_objetivo = 0.0
                    pantalla_actual = "resultado" if motor.detenida else "partida"
                elif distribucion.tab_ge.collidepoint(pos) or distribucion.tab_gm.collidepoint(pos):
                    if distribucion.tab_ge.collidepoint(pos):
                        grafo, red = ge, "GE"
                        elegido = buscar_posicion_unica(ge, "base")
                    else:
                        grafo, red = gm, "GM"
                        elegido = buscar_posicion_unica(gm, "entrada")
                    scroll = 0
                elif distribucion.area.collidepoint(pos):
                    vertice = vertice_en_clic(pos, centros_por_red[red])
                    if vertice is not None:
                        elegido = vertice
                        scroll = 0
            elif pantalla_actual in ("partida", "resultado"):
                if rueda and distribucion.panel.collidepoint(pos):
                    if panel_actual == "principal" and red_partida == "GE":
                        ordenes.desplazar(evento.y)
                    elif panel_actual == "registro":
                        registro.desplazar(evento.y, distribucion.panel)
                    else:
                        if panel_actual == "principal" and red_partida == "GM":
                            maximo = max(0, len(estado.maquinas) - filas_convoy(distribucion.panel))
                        else:
                            visibles = ordenes.lineas_consulta if red_partida == "GE" else distribucion.lineas_panel
                            maximo = max(0, len(lineas_panel) - visibles)
                        scroll_panel = max(0, min(scroll_panel - evento.y, maximo))
                if clic:
                    pestana = next((
                        clave for clave, rect in distribucion.pestanas_panel.items()
                        if rect.collidepoint(pos)
                    ), None)
                    if panel_actual == "registro" and distribucion.filtro.collidepoint(pos):
                        solo_operaciones = not solo_operaciones
                        registro.volver_al_inicio()
                    elif pantalla_actual == "resultado":
                        if distribucion.volver_partida.collidepoint(pos):
                            pantalla_actual = "inicio"
                    elif distribucion.pausar.collidepoint(pos):
                        pantalla_actual = "pausa"
                    elif pestana is not None:
                        if pestana == "ruta" and panel_actual != "ruta":
                            ordenes.abrir_consulta()
                        panel_actual = pestana
                        scroll_panel = 0
                    elif distribucion.tab_ge.collidepoint(pos):
                        red_partida = "GE"
                        scroll_panel = 0
                    elif distribucion.tab_gm.collidepoint(pos):
                        red_partida = "GM"
                        scroll_panel = 0
                    elif red_partida == "GE" and panel_actual == "principal":
                        ordenes.clic(pos, centros_por_red["GE"])
                        estado = motor.snapshot()
                    elif red_partida == "GE" and panel_actual == "ruta":
                        if ordenes.clic_ruta(pos, centros_por_red["GE"], estado.puentes):
                            panel_actual = "principal"
                        scroll_panel = 0
            elif pantalla_actual == "pausa" and clic:
                if distribucion.continuar.collidepoint(pos):
                    pantalla_actual = "partida"
                elif distribucion.volver_partida.collidepoint(pos):
                    pantalla_actual = "inicio"

        if not abierta:
            break
        area = distribucion.area
        panel = distribucion.panel
        pantalla.fill("#DDE8DB")
        pygame.draw.rect(pantalla, "#203D35", (0, 0, pantalla.get_width(), 108))
        if pantalla_actual == "inicio":
            raton = posicion_en_lienzo(pygame.mouse.get_pos(), ventana, pantalla)
            menu.dibujar(pantalla, fuente, raton)
        elif pantalla_actual == "vista_previa":
            guia = presentar_escenario(escenario["guia"])
            texto(pantalla, titulo, guia.titulo, (24, 17), "white")
            boton(pantalla, fuente, distribucion.volver, "Volver al inicio", False)
            boton(pantalla, fuente, distribucion.tab_ge, "Elevado · GE", red == "GE")
            boton(pantalla, fuente, distribucion.tab_gm, "Laberinto · GM", red == "GM")
            boton(pantalla, fuente, distribucion.abrir_otro, "Abrir otro JSON", False)
            boton(pantalla, fuente, distribucion.iniciar, "Iniciar partida", True)
            total_lineas = len(detalles(grafo, elegido, ruta, plan, fuente, panel.width - 30))
            scroll = min(scroll, max(0, total_lineas - distribucion.lineas_previa))
            dibujar_vista_previa(
                pantalla, fuente, area, panel, grafo, centros_por_red[red], elegido, ruta, plan,
                scroll, recursos, paisajes[red], base, soldados_iniciales,
            )
            indicacion = Indicacion(
                f"{nombre} · Antes de empezar", guia.texto + " Iniciar partida abre las órdenes en GE.",
            )
            dibujar_indicacion(pantalla, fuente, negrita, distribucion.pie, indicacion, retrato)
        else:
            grafo_partida = motor.transporte.ge if red_partida == "GE" else motor.grafo
            rutas_ge = {}
            if panel_actual == "ruta" and red_partida == "GE":
                rutas_ge = ordenes.consultar_rutas(estado.puentes)
            eventos = motor.eventos
            medios.actualizar(eventos)
            indicacion = indicar_partida(
                escenario["guia"], estado, eventos, ordenes, red_partida, panel_actual,
            )
            if pantalla_actual == "pausa":
                indicacion = Indicacion("En pausa", "Pulsa Continuar o Esc para volver a la partida.")
            dibujar_partida(
                pantalla, fuente, titulo, area, grafo_partida,
                centros_por_red[red_partida], encuadre, estado, ordenes,
                rutas_ge, recursos, paisajes[red_partida], panel_actual, medios,
            )
            lineas_panel = []
            if panel_actual == "ruta":
                lineas_panel = [
                    linea
                    for mensaje in lineas_consulta(red_partida, estado, rutas_ge)
                    for linea in ajustar_lineas(mensaje, fuente, panel.width - 32)
                ]
            visibles = distribucion.lineas_panel
            if panel_actual == "ruta" and red_partida == "GE":
                visibles = ordenes.lineas_consulta
            total = len(lineas_panel)
            if panel_actual == "principal" and red_partida == "GM":
                total = len(estado.maquinas)
                visibles = filas_convoy(panel)
            scroll_panel = min(scroll_panel, max(0, total - visibles))
            dibujar_panel_partida(
                pantalla, fuente, panel, red_partida, estado, ordenes, panel_actual,
                distribucion.filtro, solo_operaciones, lineas_panel, scroll_panel,
                visibles, indicacion.accion, iconos, registro, rutas_ge,
            )
            dibujar_indicacion(pantalla, fuente, negrita, distribucion.pie, indicacion, retrato)
            if pantalla_actual == "partida":
                boton(pantalla, fuente, distribucion.pausar, "Pausa", False)
                boton(pantalla, fuente, distribucion.tab_ge, "Elevado · GE", red_partida == "GE")
                boton(pantalla, fuente, distribucion.tab_gm, "Laberinto · GM", red_partida == "GM")
                nombres = ("Órdenes" if red_partida == "GE" else "Convoy", "Consultar ruta", "Registro")
                for (clave, rect), etiqueta in zip(distribucion.pestanas_panel.items(), nombres):
                    boton(pantalla, fuente, rect, etiqueta, panel_actual == clave)
            else:
                # El panel de pausa o resultado se pinta encima del velo.
                velo.fill((18, 30, 24, 145))
                if pantalla_actual == "resultado":
                    pantalla.blit(velo, area.topleft, area)
                else:
                    pantalla.blit(velo, (0, 0))
                cuadro = distribucion.cuadro
                pygame.draw.rect(pantalla, "white", cuadro, border_radius=12)
                pygame.draw.rect(pantalla, "#28584D", cuadro, width=2, border_radius=12)
                if pantalla_actual == "pausa":
                    dibujar_pausa(
                        pantalla, fuente, titulo, cuadro, distribucion.continuar, distribucion.volver_partida,
                    )
                elif pantalla_actual == "resultado":
                    dibujar_resultado(pantalla, fuente, titulo, cuadro, distribucion.volver_partida, estado)
        presentar(ventana, pantalla)
    pygame.quit()


if __name__ == "__main__":
    abrir_visor()
