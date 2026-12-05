from pathlib import Path
from tkinter import Tk, filedialog, messagebox

import pygame

from interfaz.componentes import (
    DistribucionVisor, TAMANO_INICIAL, ajustar_lineas, boton,
    lienzo_para, posicion_en_lienzo, presentar, texto, vertice_en_clic,
)
from interfaz.formato_ruta import formatear_resultado
from interfaz.guia_partida import OBJETIVO, Indicacion, indicar_partida, presentar_escenario
from interfaz.ordenes_ge import OrdenesGE
from interfaz.paisaje import crear_paisaje_ge
from interfaz.recursos_mapa import GROSOR_PUENTE, RecursosMapa
from interfaz.unidades_mapa import MediosTraslado
from modelo.cargador import buscar_posicion_unica, cargar_escenario
from simulacion.escenario import crear_motor, planificar_escenario


def elegir_archivo():
    # The native file picker returns the chosen path or an empty string.
    raiz = Tk()
    raiz.withdraw()
    try:
        ruta = filedialog.askopenfilename(
            parent=raiz,
            title="Abrir escenario",
            initialdir=str(Path(__file__).resolve().parent.parent / "escenarios"),
            filetypes=[("Escenario JSON", "*.json")],
        )
        if ruta:
            try:
                return Path(ruta).name, cargar_escenario(ruta)
            except ValueError as error:
                messagebox.showerror("Revisa el escenario", str(error), parent=raiz)
            except OSError:
                messagebox.showerror(
                    "Revisa el escenario",
                    f"No se pudo leer {Path(ruta).name}. Comprueba que el archivo siga disponible.",
                    parent=raiz,
                )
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
    return encuadre, centros, crear_paisaje_ge(ge, centros["GE"], area)


def etiqueta_mapa(pantalla, fuente, frase, posicion, color="#24453D"):
    imagen = fuente.render(frase, True, color)
    zona = imagen.get_rect(midbottom=posicion)
    pygame.draw.rect(pantalla, "#FDFAEB", zona.inflate(7, 3), border_radius=5)
    pantalla.blit(imagen, zona)


def dibujar_conteo_base(pantalla, fuente, centro, cantidad):
    x, y = centro
    etiqueta_mapa(pantalla, fuente, f"{cantidad} en base", (x, y - 19))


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
            c["tipo"] != "camino" or nombre in tramos_ruta or nombre in aristas_moto
            or not c["habilitada"]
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
        if nombre in destinos_disponibles:
            pygame.draw.circle(pantalla, "#1E654B", centro, 23, width=3)
        if nombre == elegido:
            pygame.draw.circle(pantalla, "#D69A38", centro, 16)
        tipo = grafo.posiciones[nombre]["tipo"]
        if nombre in torres or tipo == "base":
            sprite = "torre" if nombre in torres else "base"
            if not recursos.dibujar_sprite(pantalla, sprite, centro):
                marca = pygame.Rect(0, 0, 20, 20)
                marca.center = centro
                color = "#5B478A" if nombre in torres else "#28584D"
                pygame.draw.rect(pantalla, color, marca, border_radius=3)
        else:
            color = "#A67531" if tipo == "candidato" else "#28584D"
            pygame.draw.circle(pantalla, color, centro, 10)
        if grafo.red == "GE":
            etiqueta_mapa(pantalla, fuente, nombre, (centro[0], centro[1] + 43))
        else:
            etiqueta = fuente.render(nombre, True, "#24453D")
            pantalla.blit(etiqueta, etiqueta.get_rect(midtop=(centro[0], centro[1] + 16)))


def detalles(grafo, elegido, ruta, plan, fuente, ancho):
    p = grafo.posiciones[elegido]
    lineas = [elegido, p["tipo"], f"Coordenadas: ({p['x']}, {p['y']})"]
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
        lineas.append(f"{vecino} · {id_arista} ({c['tipo']})")
        if c["habilitada"]:
            for medio, tiempo in c["tiempos"].items():
                lineas.append(f"   {medio}: {tiempo:g} s")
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
    if grafo.red == "GM":
        lineas.extend(
            ["", "Ruta inicial", " → ".join(ruta.ruta), f"Tiempo: {ruta.tiempo:g} s"]
        )
    return [parte for linea in lineas for parte in ajustar_lineas(linea, fuente, ancho)]


def dibujar_inicio(pantalla, fuente, titulo, distribucion):
    texto(pantalla, titulo, "Defensa del corredor", (24, 17), "white")
    boton(pantalla, fuente, distribucion.abrir, "Abrir escenario JSON", True)
    boton(pantalla, fuente, distribucion.salir, "Salir", False)
    area = distribucion.area
    pygame.draw.rect(pantalla, "#F6FAF1", area, border_radius=14)
    x, y = area.x + 24, area.y + 28
    texto(pantalla, titulo, "Defiende la salida del laberinto", (x, y))
    for i, linea in enumerate(ajustar_lineas(OBJETIVO, fuente, area.width - 48)):
        texto(pantalla, fuente, linea, (x, y + 45 + i * 22))
    texto(pantalla, titulo, "GE · Despliega a tus soldados", (x, y + 125))
    for i, linea in enumerate(ajustar_lineas(
        "Compra en Base y lleva refuerzos a las torres para que empiecen a atacar.", fuente, area.width - 48
    )):
        texto(pantalla, fuente, linea, (x, y + 167 + i * 22))
    texto(pantalla, titulo, "GM · Sigue al convoy", (x, y + 220))
    for i, linea in enumerate(ajustar_lineas(
        "El convoy avanza solo. Desde GM puedes ver su ruta, sus máquinas y sus puntos de vida.",
        fuente, area.width - 48,
    )):
        texto(pantalla, fuente, linea, (x, y + 262 + i * 22))
    panel = distribucion.panel
    pygame.draw.rect(pantalla, "#F6FAF1", panel, border_radius=14)
    texto(pantalla, titulo, "Elige una partida", (panel.x + 18, y))
    opciones = (
        ("mapas_prueba.json", "Aprende a comprar y enviar tu primer soldado."),
        ("operaciones.json", "Practica el derrumbe, la reparación y el reparto del helicóptero."),
    )
    for i, (archivo, detalle) in enumerate(opciones):
        fila = y + 66 + i * 105
        texto(pantalla, fuente, archivo, (panel.x + 18, fila), "#296952")
        for j, linea in enumerate(ajustar_lineas(detalle, fuente, panel.width - 36)):
            texto(pantalla, fuente, linea, (panel.x + 18, fila + 25 + j * 22))


def dibujar_indicacion(pantalla, fuente, negrita, rect, indicacion):
    pygame.draw.rect(pantalla, "#EEF5E8", rect, border_radius=9)
    texto(pantalla, negrita, indicacion.titulo, (rect.x + 12, rect.y + 3))
    for i, linea in enumerate(ajustar_lineas(indicacion.texto, fuente, rect.width - 24)):
        texto(pantalla, fuente, linea, (rect.x + 12, rect.y + 23 + i * 16))


def dibujar_vista_previa(
    pantalla, fuente, area, panel, grafo, centros, elegido, ruta, plan,
    scroll, recursos, paisaje_ge, base, soldados_iniciales,
):
    pygame.draw.rect(pantalla, "white", area, border_radius=12)
    pygame.draw.rect(pantalla, "white", panel, border_radius=12)
    pantalla.set_clip(area)
    if grafo.red == "GE":
        pantalla.blit(paisaje_ge, area.topleft)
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
        texto(pantalla, fuente, linea, (panel.x + 15, panel.y + 15 + i * 24))
    pantalla.set_clip(None)


def dibujar_unidades_ge(pantalla, fuente, area, centros, encuadre, estado, base, medios, recursos):
    dibujar_conteo_base(pantalla, fuente, centros[base], len(estado.soldados_en_base))
    if medios.mostrar_en_base(estado.soldados_en_base):
        x, y = centros[base]
        recursos.dibujar_sprite(pantalla, "soldado", (x - 28, y + 3))
    for torre in estado.torres:
        x, y = centros[torre["vertice"]]
        etiqueta_mapa(pantalla, fuente, f"{torre['ocupados']}/{torre['capacidad']}", (x, y - 19))
        if medios.mostrar_en_torre(torre["soldados"]):
            recursos.dibujar_sprite(pantalla, "soldado", (x - 28, y + 3))
    for vertice, (cantidad, direccion) in estado.motos_en_destino.items():
        x, y = centros[vertice]
        recursos.dibujar_sprite(pantalla, "moto", (x + 33, y + 7), direccion)
        if cantidad > 1:
            etiqueta_mapa(pantalla, fuente, f"×{cantidad}", (x + 50, y - 3))

    marcas = {"pie": "P", "moto": "M", "helicoptero": "H"}
    for viaje in estado.traslados:
        centro = punto_en_pantalla(viaje["x"], viaje["y"], area, encuadre)
        medio = viaje["medio"]
        sprite = "soldado" if medio == "pie" else medio
        direccion = viaje["direccion"] if medio in ("pie", "moto") else None
        if not recursos.dibujar_sprite(pantalla, sprite, centro, direccion):
            pygame.draw.circle(pantalla, "#214F80", centro, 11)
            texto(pantalla, fuente, marcas[medio], (centro[0] - 5, centro[1] - 10), "white")
        if viaje["espera"]:
            etiqueta_mapa(pantalla, fuente, "En espera", (centro[0], centro[1] - 17), "#91652C")
        elif len(viaje["soldados"]) > 1:
            etiqueta_mapa(pantalla, fuente, f"×{len(viaje['soldados'])}", (centro[0] + 17, centro[1] - 6))
    for reparacion in estado.reparaciones:
        centro = punto_en_pantalla(reparacion["x"], reparacion["y"], area, encuadre)
        etiqueta_mapa(pantalla, fuente, f"{reparacion['restante']:.1f} s", (centro[0], centro[1] + 26))


def dibujar_partida(
    pantalla, fuente, titulo, area, grafo, centros, encuadre, estado, ordenes,
    rutas_ge, recursos, paisaje_ge, panel_actual, medios,
):
    nombre = "Red elevada · Tus órdenes" if grafo.red == "GE" else "Laberinto · Avance del convoy"
    texto(pantalla, titulo, nombre, (24, 17), "white")
    pygame.draw.rect(pantalla, "white", area, border_radius=12)
    pantalla.set_clip(area)
    if grafo.red == "GE":
        pantalla.blit(paisaje_ge, area.topleft)
        torres = {torre["vertice"] for torre in estado.torres}
        pie = rutas_ge.get("pie")
        moto = rutas_ge.get("moto")
        aristas_pie = [tramo.id_arista for tramo in pie.tramos] if pie else []
        aristas_moto = [tramo.id_arista for tramo in moto.tramos] if moto else []
        aristas_reparacion = ()
        destinos = ()
        elegido = ordenes.destino_ruta if panel_actual == "ruta" else None
        if panel_actual == "principal":
            elegido = ordenes.origen if ordenes.modo == "origen" else ordenes.destino
            vista = ordenes.vista_orden()
            destinos = ordenes.destinos_disponibles()
            if vista.valida:
                if ordenes.medio == "pie":
                    aristas_pie = vista.aristas
                elif ordenes.medio == "moto":
                    aristas_moto = vista.aristas
                elif ordenes.medio == "reparar":
                    aristas_reparacion = vista.aristas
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
            pantalla, fuente, area, centros, encuadre, estado, ordenes.motor.transporte.base,
            medios, recursos,
        )
        pantalla.set_clip(None)
        return

    convoy = estado.convoy
    ruta = convoy["ruta_elegida"]
    aristas_ruta = ruta["aristas"] if ruta is not None else []
    dibujar_mapa(pantalla, fuente, grafo, centros, None, aristas_ruta, recursos)
    if convoy["maquinas_vivas"] > 0:
        centro = punto_en_pantalla(convoy["x"], convoy["y"], area, encuadre)
        if not recursos.dibujar_sprite(pantalla, "convoy", centro):
            pygame.draw.circle(pantalla, "white", centro, 9)
            pygame.draw.circle(pantalla, "#B45134", centro, 7)
    pantalla.set_clip(None)


def lineas_consulta(red, estado, rutas_ge):
    if red == "GE":
        if not rutas_ge:
            return ["Marca un origen y un destino distintos."]
        lineas = ["Verde: a pie · Azul: moto", ""]
        for medio, nombre in (("pie", "A pie"), ("moto", "Moto")):
            resultado = rutas_ge[medio]
            lineas.extend(formatear_resultado(resultado, nombre).splitlines())
            if not resultado.hay_ruta:
                lineas.append("Las conexiones habilitadas no forman un camino completo.")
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
    ]


def lineas_registro(ordenes, solo_operaciones):
    eventos = [(i, 1, evento) for i, evento in enumerate(ordenes.motor.eventos)]
    eventos.extend((i, 0, evento) for i, evento in ordenes.rechazos)
    eventos.sort(key=lambda entrada: entrada[:2])
    lineas = []
    for _, _, evento in reversed(eventos):
        tipo = evento["tipo"]
        if solo_operaciones and tipo == "ATAQUE":
            continue
        prefijo = ""
        if tipo in ("ORDEN_RECHAZADA", "COMPRA_RECHAZADA"):
            prefijo = "Rechazada · "
        elif tipo in ("COMPRA", "TRASLADO", "REPARACION"):
            prefijo = "Aceptada · "
        lineas.append(f"{evento['tiempo']:.2f} s · {prefijo}{evento['detalle']}")
    return lineas or ["Todavía no hay eventos."]


def lineas_del_panel(panel_actual, red, estado, ordenes, rutas_ge, solo_operaciones, fuente, ancho):
    if panel_actual == "ruta":
        mensajes = lineas_consulta(red, estado, rutas_ge)
    elif panel_actual == "registro":
        mensajes = lineas_registro(ordenes, solo_operaciones)
    else:
        mensajes = [
            f"{m['id']} · {m['tipo']} · {m['hp_actual']:g}/{m['hp_maximo']:g} HP"
            for m in estado.maquinas
        ]
    return [linea for mensaje in mensajes for linea in ajustar_lineas(mensaje, fuente, ancho)]


def dibujar_panel_partida(
    pantalla, fuente, panel, red, estado, ordenes, panel_actual, filtro, solo_operaciones,
    lineas, scroll, visibles, sugerencia,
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
    else:
        if panel_actual == "ruta" and red == "GE":
            ordenes.dibujar_marcadores(pantalla, fuente)
        elif panel_actual == "registro":
            etiqueta = "Mostrar también ataques" if solo_operaciones else "Ocultar ataques"
            boton(pantalla, fuente, filtro, etiqueta, True)
        elif panel_actual == "principal":
            texto(pantalla, fuente, "Máquinas del convoy", (x, y + 76))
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
    distribucion = DistribucionVisor(pantalla.get_size())
    recursos = RecursosMapa()
    pygame.display.set_caption("Defensa del corredor")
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
        if pantalla_actual == "partida":
            tiempo_objetivo += segundos
            motor.ejecutar(hasta=tiempo_objetivo)
            estado = motor.snapshot()
            if motor.detenida:
                pantalla_actual = "resultado"
                panel_actual = "registro"
                scroll_panel = 0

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
                distribucion = DistribucionVisor(pantalla.get_size())
                if escenario is not None:
                    encuadre, centros_por_red, paisaje_ge = preparar_mapas(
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
            if clic and (
                (pantalla_actual == "inicio" and distribucion.abrir.collidepoint(pos))
                or (pantalla_actual == "vista_previa" and distribucion.abrir_otro.collidepoint(pos))
            ):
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
                    encuadre, centros_por_red, paisaje_ge = preparar_mapas(
                        ge, gm, distribucion.area, recursos,
                    )
                    scroll = 0
                    pantalla_actual = "vista_previa"
                continue

            if pantalla_actual == "inicio" and clic:
                if distribucion.salir.collidepoint(pos):
                    abierta = False
                    break
            elif pantalla_actual == "vista_previa":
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
                    ordenes = OrdenesGE(motor, distribucion.panel)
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
                    else:
                        maximo = max(0, len(lineas_panel) - distribucion.lineas_panel)
                        scroll_panel = max(0, min(scroll_panel - evento.y, maximo))
                if clic:
                    pestana = next((
                        clave for clave, rect in distribucion.pestanas_panel.items()
                        if rect.collidepoint(pos)
                    ), None)
                    if panel_actual == "registro" and distribucion.filtro.collidepoint(pos):
                        solo_operaciones = not solo_operaciones
                        scroll_panel = 0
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
                        ordenes.clic_ruta(pos, centros_por_red["GE"])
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
            dibujar_inicio(pantalla, fuente, titulo, distribucion)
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
                scroll, recursos, paisaje_ge, base, soldados_iniciales,
            )
            indicacion = Indicacion(
                f"{nombre} · Antes de empezar", guia.texto + " Iniciar partida abre las órdenes en GE.",
            )
            dibujar_indicacion(pantalla, fuente, negrita, distribucion.pie, indicacion)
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
                rutas_ge, recursos, paisaje_ge, panel_actual, medios,
            )
            lineas_panel = lineas_del_panel(
                panel_actual, red_partida, estado, ordenes, rutas_ge, solo_operaciones,
                fuente, panel.width - 32,
            )
            visibles = distribucion.lineas_panel
            scroll_panel = min(scroll_panel, max(0, len(lineas_panel) - visibles))
            dibujar_panel_partida(
                pantalla, fuente, panel, red_partida, estado, ordenes, panel_actual,
                distribucion.filtro, solo_operaciones, lineas_panel, scroll_panel,
                visibles, indicacion.accion,
            )
            dibujar_indicacion(pantalla, fuente, negrita, distribucion.pie, indicacion)
            if pantalla_actual == "partida":
                boton(pantalla, fuente, distribucion.pausar, "Pausa", False)
                boton(pantalla, fuente, distribucion.tab_ge, "Elevado · GE", red_partida == "GE")
                boton(pantalla, fuente, distribucion.tab_gm, "Laberinto · GM", red_partida == "GM")
                nombres = ("Órdenes" if red_partida == "GE" else "Convoy", "Consultar ruta", "Registro")
                for (clave, rect), etiqueta in zip(distribucion.pestanas_panel.items(), nombres):
                    boton(pantalla, fuente, rect, etiqueta, panel_actual == clave)
            else:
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
