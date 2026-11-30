# ProyectoGrafos

Proyecto del curso **Estructuras de Datos**: simulación de la defensa de un corredor estratégico con dos grafos independientes, **GE** (red elevada de caminos, puentes y posiciones defensivas) y **GM** (laberinto inferior por el que avanza el convoy enemigo).

El estado actual corresponde al corte de trabajo **“Aplicar la búsqueda en ambos mapas”**: ya están implementados el núcleo de Dijkstra, el servicio de rutas, el cálculo de peligro, la navegación reactiva del convoy y la presentación del tiempo de viaje.

> Este repositorio todavía **no contiene la entrega final completa**. La sección [Estado frente al proyecto](#estado-frente-al-proyecto) detalla qué está implementado y qué falta.

---

## 1. Resumen de lo implementado

Actualmente el proyecto permite:

- Representar los grafos **GE** y **GM** con estructuras propias.
- Agregar vértices, caminos, puentes y corredores con validaciones.
- Consultar rutas mínimas con **Dijkstra**.
- Calcular rutas por medio de transporte:
  - GE: `"pie"` y `"moto"`.
  - GM: `"convoy"`.
- Respetar el estado de los puentes: un puente destruido no se usa en las rutas.
- Mostrar el **tiempo real de viaje** de cada ruta.
- Calcular el peligro de un corredor en su **inicio, punto medio y final**.
- Usar la fórmula de decisión del convoy:

  ```text
  w(e) = t(e) + alpha * P(e)
  ```

- Recalcular la ruta del convoy en cada cruce.
- Avanzar únicamente por el primer corredor de la ruta elegida.
- Si la ruta implica retroceder, buscar una primera salida alternativa.
- Permitir el retroceso cuando no exista alternativa.
- Simular el avance del convoy y acumular el tiempo total.
- Ejecutar todas las pruebas sin necesidad de Pygame.

---

## 2. Estructura del proyecto

```text
ProyectoGrafos/
├── main.py                         # Demostración del flujo completo
├── algoritmos/
│   ├── __init__.py
│   ├── dijkstra.py                 # Núcleo puro de Dijkstra
│   └── recorridos_y_prim.py        # BFS, DFS y Prim
├── modelo/
│   ├── __init__.py
│   ├── grafos.py                   # Clase Grafo para GE y GM
│   ├── entidades.py                # Defensor
│   ├── peligro.py                  # Cálculo de peligro y pesos
│   └── cargador.py                 # Vacío: carga JSON pendiente
├── servicios/
│   ├── __init__.py
│   ├── rutas.py                    # Servicio de rutas
│   └── convoy.py                   # Navegación reactiva del convoy
├── interfaz/
│   ├── __init__.py
│   ├── formato_ruta.py             # Presentación en texto
│   └── practica_moto.py            # Demo suelta de Pygame
├── pruebas/
│   ├── __init__.py
│   ├── prueba_ge.py                # Prueba manual de GE
│   ├── prueba_gm.py                # Prueba manual de GM
│   ├── test_dijkstra.py
│   ├── test_peligro.py
│   ├── test_rutas.py
│   ├── test_convoy.py
│   └── test_formato.py
└── README.md
```

---

## 3. Arquitectura

El proyecto separa claramente modelo, algoritmos, servicios y presentación.

```text
main.py
  │
  ├── interfaz/formato_ruta.py
  │
  ├── servicios/convoy.py
  │        └── servicios/rutas.py
  │                  └── algoritmos/dijkstra.py
  │
  └── modelo/
           ├── grafos.py
           ├── entidades.py
           └── peligro.py
```

Reglas de dependencia:

- `algoritmos/dijkstra.py` **no conoce** `Grafo`, puentes, peligro, interfaz ni Pygame.
- `servicios/rutas.py` consume Dijkstra y traduce el grafo a pesos.
- `servicios/convoy.py` consume el servicio de rutas, no Dijkstra directamente.
- `interfaz/` solo formatea y muestra resultados.
- `pruebas/` verifica cada capa sin ejecutar Pygame.

### Núcleo de Dijkstra

El núcleo recibe una función que devuelve los vecinos y sus pesos:

```python
dijkstra(inicio, vecinos_de)
```

Ejemplo:

```python
vecinos = {
    "E": {"I": 3.0, "S": 10.0},
    "I": {"E": 3.0, "S": 4.0},
    "S": {"E": 10.0, "I": 4.0},
}

distancias, anteriores = dijkstra("E", lambda v: vecinos[v])
```

Así el algoritmo puede probarse con diccionarios simples, sin depender del modelo del proyecto.

---

## 4. Modelo de grafos

### `modelo/grafos.py` — clase `Grafo`

Un objeto `Grafo` se crea con `"GE"` o `"GM"`:

```python
ge = Grafo("GE")
gm = Grafo("GM")
```

Cada grafo almacena:

| Atributo | Contenido |
|---|---|
| `posiciones` | Datos de cada vértice: coordenadas y tipo |
| `adyacencia` | Vecinos de cada vértice y el ID de la arista que los conecta |
| `conexiones` | Ficha completa de cada arista: tipo, tiempos, estado, resistencia |

### Grafo elevado GE

Tipos de posición:

- `base`
- `candidato`
- `transito`
- `helipuerto`

Conexiones:

- caminos;
- puentes.

Los puentes tienen:

- resistencia máxima;
- resistencia actual;
- estado habilitado o destruido.

Métodos principales:

- `agregar_vertice(...)`
- `agregar_arista(...)`
- `obtener_vecinos(origen, medio)`
- `finalizar_cruce_moto(id_arista)`
- `finalizar_reparacion(id_arista)`

### Grafo del laberinto GM

Tipos de posición:

- `entrada`
- `salida`
- `interseccion`

Conexiones:

- corredores con longitud y velocidad.

El tiempo de un corredor se calcula como:

```text
t(e) = l(e) / v(e)
```

Métodos principales:

- `agregar_corredor(...)`
- `obtener_vecinos(origen, "convoy")`

### Validaciones actuales

- IDs únicos y no vacíos.
- Coordenadas finitas; en GE deben ser positivas.
- Tipos válidos según el grafo.
- No se permite más de una base, entrada o salida. La existencia obligatoria de esos vértices queda pendiente de una validación global del escenario.
- Extremos de una arista existentes y distintos.
- Sin auto-lazos ni aristas duplicadas entre el mismo par de vértices.
- Tiempos positivos.
- Puentes con resistencia entera positiva.
- Corredores con longitud y velocidad positivas.

---

## 5. Peligro

### `modelo/entidades.py` — `Defensor`

```python
class Defensor(NamedTuple):
    x: float
    y: float
    dano: float
    frecuencia: float
    alcance_efectivo: float
```

`alcance_efectivo` debe incluir el alcance base y la altura de la torre:

```text
Ref = Rbase * (1 + beta * z)
```

### `modelo/peligro.py`

Funciones:

- `posicion_corredor(grafo, id_arista)`: coordenadas de los extremos.
- `punto_medio(grafo, id_arista)`: punto medio horizontal.
- `distancia(punto_a, punto_b)`: distancia euclidiana.
- `tasa_danio(punto, defensores)`: suma `dano * frecuencia` de los defensores que alcanzan el punto.
- `peligro_corredor(grafo, id_arista, defensores, medio)`: evalúa inicio, medio y final; devuelve `P(e)`.
- `peso_corredor(...)`: devuelve `w(e) = t(e) + alpha * P(e)`.

Fórmulas:

```text
D(q) = suma de dano * frecuencia de cada soldado que alcanza q

P(e) = promedio(D(inicio), D(medio), D(final)) * t(e)

w(e) = t(e) + alpha * P(e)
```

En esta estimación cada soldado cuenta una sola vez, incluyendo al artillero.

---

## 6. Servicio de rutas

### `servicios/rutas.py`

#### `Tramo`

Representa una arista recorrida:

- `origen`
- `destino`
- `id_arista`
- `tipo`
- `tiempo`
- `peligro`
- `peso`
- `habilitada`
- `resistencia_actual`
- `resistencia_maxima`

#### `ResultadoRuta`

```python
class ResultadoRuta(NamedTuple):
    costo: float
    tiempo: float
    peligro: float
    ruta: list[str]
    tramos: list[Tramo]
```

Diferencias importantes:

- `costo`: valor que optimiza Dijkstra.
- `tiempo`: tiempo real de viaje, siempre en segundos.
- `peligro`: peligro acumulado de la ruta.

Sin peligro:

```text
costo == tiempo
```

Con peligro:

```text
costo = tiempo + alpha * peligro
```

#### `EstadoPuente`

Guarda:

- `id_arista`
- `origen`
- `destino`
- `habilitada`
- `resistencia_actual`
- `resistencia_maxima`

#### `ServicioRutas`

```python
servicio = ServicioRutas(grafo, alpha=0.0, defensores=None)
```

Métodos principales:

| Método | Qué hace |
|---|---|
| `camino_minimo(inicio, fin, medio=None, usar_peligro=False)` | Calcula la ruta mínima y devuelve un `ResultadoRuta` |
| `rutas_por_medio(inicio, fin, usar_peligro=False)` | Devuelve las rutas de GE por `pie` y `moto`, o la de GM por `convoy` |
| `tramo_directo(origen, destino, medio=None, usar_peligro=False)` | Devuelve la arista directa entre dos vértices, si existe |
| `estado_puentes()` | Devuelve el estado de todos los puentes de GE |

Comportamiento:

- Si no se indica medio, GE usa `"pie"` y GM usa `"convoy"`.
- Las conexiones deshabilitadas no se incluyen.
- Los puentes destruidos no se usan en las rutas.
- Si no hay ruta, devuelve `ResultadoRuta.invalida()`.

---

## 7. Navegación reactiva del convoy

### `servicios/convoy.py`

#### `Decision`

```python
class Decision(NamedTuple):
    siguiente: str | None
    resultado: ResultadoRuta
    retrocede: bool
    motivo: str
```

`retrocede` indica que se aplicó la regla de retroceso: se encontró una alternativa o se permitió volver al vértice anterior.

#### `ServicioConvoy`

```python
convoy = ServicioConvoy(servicio_rutas, salida="S", usar_peligro=True)
```

Métodos:

| Método | Qué hace |
|---|---|
| `decidir(actual, anterior)` | Recalcula la ruta y decide el siguiente corredor |
| `avanzar(actual, anterior)` | Avanza un corredor completo y devuelve el tiempo del tramo |
| `simular(entrada, anterior=None, max_pasos=100)` | Recorre el laberinto recalculando en cada vértice |

Regla de navegación:

1. Calcular la mejor ruta desde el vértice actual hasta la salida.
2. Si no hay ruta, detenerse.
3. Si ya está en la salida, detenerse.
4. Tomar `ruta[1]` como siguiente corredor.
5. Si el siguiente corredor no es el vértice anterior, avanzar.
6. Si es el vértice anterior, buscar una primera salida alternativa.
7. Elegir la alternativa de menor costo.
8. Si no existe alternativa, permitir el retroceso.

La simulación acumula el **tiempo real** de cada tramo, no el costo con peligro.

---

## 8. Presentación

### `interfaz/formato_ruta.py`

Funciones:

- `formatear_resultado(resultado, titulo=None)`
- `formatear_rutas_por_medio(resultados)`
- `formatear_estado_puentes(estado)`
- `mostrar_resultado(resultado, titulo=None)`

Ejemplo de salida:

```text
Ruta inicial del laberinto
Ruta: E -> I -> S
Tiempo de viaje: 7.00 s
```

Con peligro:

```text
Evaluación del corredor E -> I con peligro
Ruta: E -> I
Tiempo de viaje: 3.00 s
Peligro acumulado: 10.00
Costo con peligro: 8.00
```

Con puentes:

```text
Ruta MOTO
Ruta: B -> A
Tiempo de viaje: 2.00 s
Puente P1: habilitado (2/2)
```

Sin ruta:

```text
Sin ruta disponible
```

> La integración con Pygame todavía no dibuja estos datos en el mapa. El tiempo ya está disponible en `ResultadoRuta.tiempo` y en el formateador.

---

## 9. Algoritmos existentes

### `algoritmos/dijkstra.py`

- `dijkstra(inicio, vecinos_de)`
- `reconstruir_ruta(anteriores, inicio, fin)`

Complejidad aproximada:

```text
O((V + E) log V)
```

Usa `heapq` de la librería estándar y no delega en NetworkX ni en bibliotecas de grafos.

### `algoritmos/recorridos_y_prim.py`

- `recorrido_anchura(grafo, inicio, medio=None)`
- `recorrido_profundidad(grafo, inicio, medio=None)`
- `Prim(grafo, inicio)`

`Prim` construye el árbol de expansión mínima usando el tiempo a pie y devuelve:

```python
arbol, distancia = Prim(ge, "B")
```

---

## 10. Ejecución

### Requisitos

- Python 3.12 o compatible.
- Para el núcleo, servicios y pruebas: solo librería estándar.
- Para la demo de Pygame: `pygame`.

Instalación opcional de Pygame:

```powershell
python -m pip install pygame
```

### Demostración principal

```powershell
python main.py
```

Para ver correctamente las tildes en PowerShell:

```powershell
$env:PYTHONIOENCODING="utf-8"
python main.py
```

La demo muestra:

- árbol de expansión mínima;
- rutas GE a pie y en moto;
- tiempo de cada ruta;
- estado del puente;
- destrucción y reparación del puente;
- ruta inicial del laberinto;
- cálculo de peligro;
- ruta del convoy con peligro;
- simulación del convoy y tiempo total.

### Pruebas automáticas

```powershell
python -m unittest discover -s pruebas -t . -v
```

Resultado esperado:

```text
Ran 29 tests in 0.002s
OK
```

### Pruebas manuales existentes

```powershell
python -m pruebas.prueba_ge
python -m pruebas.prueba_gm
```

### Demo de Pygame existente

```powershell
python -m interfaz.practica_moto
```

Esta demo es independiente del modelo y solo sirve como práctica de Pygame.

---

## 11. Uso desde código

### Ruta mínima en GM

```python
from modelo.entidades import Defensor
from modelo.grafos import Grafo
from servicios.rutas import ServicioRutas
from interfaz.formato_ruta import formatear_resultado

gm = Grafo("GM")
gm.agregar_vertice("E", 0, 0, "entrada")
gm.agregar_vertice("I", 6, 0, "interseccion")
gm.agregar_vertice("S", 6, 8, "salida")
gm.agregar_corredor("C1", "E", "I", longitud=6, velocidad=2)
gm.agregar_corredor("C2", "I", "S", longitud=8, velocidad=2)
gm.agregar_corredor("C3", "E", "S", longitud=10, velocidad=1)

servicio = ServicioRutas(gm)
resultado = servicio.camino_minimo("E", "S")

print(formatear_resultado(resultado, "Ruta inicial"))
```

### Ruta con peligro

```python
defensores = [Defensor(3, 0, 10, 1, 1)]
servicio = ServicioRutas(gm, alpha=0.5, defensores=defensores)

resultado = servicio.camino_minimo("E", "S", usar_peligro=True)
print(formatear_resultado(resultado, "Ruta con peligro"))
```

### Rutas por medio en GE

```python
ge = Grafo("GE")
ge.agregar_vertice("B", 1, 1, "base")
ge.agregar_vertice("A", 3, 1, "transito")
ge.agregar_arista(
    "P1",
    "B",
    "A",
    "puente",
    {"pie": 5, "moto": 2},
    resistencia_maxima=2,
)

servicio = ServicioRutas(ge)
rutas = servicio.rutas_por_medio("B", "A")

print(rutas["pie"].tiempo)   # 5.0
print(rutas["moto"].tiempo)  # 2.0
```

### Convoy reactivo

```python
from servicios.convoy import ServicioConvoy

convoy = ServicioConvoy(servicio, salida="S", usar_peligro=True)
historial, tiempo_total = convoy.simular("E")

for vertice, decision in historial:
    print(vertice, decision.siguiente, decision.motivo)
```

---

## 12. Pruebas incluidas

| Archivo | Cobertura |
|---|---|
| `test_dijkstra.py` | Ruta mínima, inicio igual a fin, vértice inalcanzable, pesos negativos o infinitos |
| `test_peligro.py` | Punto medio, tasa de daño, `P(e)`, `w(e)`, defensores fuera de alcance, sin defensores |
| `test_rutas.py` | Ruta inicial GM, rutas GE por medio, estado de puente, destrucción y reparación, peligro, tiempo vs costo, vértices inválidos |
| `test_convoy.py` | Ruta normal, primera salida alternativa, retroceso permitido, avance, simulación, salida, sin ruta |
| `test_formato.py` | Tiempo de viaje, estado de puente y mensaje sin ruta |

Total: **29 pruebas**.

---

## 13. Estado frente al proyecto

| Sección del PDF | Estado actual |
|---|---|
| 3. Representación de GE y GM | Implementada en lo esencial |
| 4. Selección de torres y cobertura | No implementada |
| 5. Soldados, combate y torres | No implementado |
| 6. Convoy, peligro y navegación reactiva | Peligro y navegación base implementados; faltan unidades y combate |
| 7. Transporte terrestre y búsqueda de caminos | Dijkstra implementado; falta el resto del transporte |
| 8. Puentes dinámicos | Destrucción y reparación básicas; falta reconstrucción temporizada con personas |
| 9. Transporte aéreo | No implementado |
| 10. Presupuesto y recursos | No implementado |
| 11. Reloj lógico y eventos | No implementado |
| 12. Persistencia JSON | `modelo/cargador.py` está vacío |
| 13. Interfaz Pygame integrada | No implementada; solo hay una práctica aislada |
| 14. Entregables y documentación | Parcial; falta documentación completa, escenarios JSON, video y comentarios en inglés |

### Fuera del alcance de este corte

- Selección completa de torres.
- Combate real.
- Compra de soldados y presupuesto.
- Capacidad y reservas de torres.
- Transporte terrestre y aéreo completo.
- Reconstrucción temporizada de puentes.
- Simulación total con reloj, eventos y condiciones de victoria.
- Carga de escenarios JSON.
- Dibujo del tiempo dentro de una ventana Pygame.
- Manual de usuario y manual técnico.

---

## 14. Decisiones de diseño

- **Dijkstra separado del modelo:** el núcleo recibe solo una función de vecinos con pesos. Esto permite probarlo sin grafos del proyecto.
- **Servicio de rutas como adaptador:** traduce medio, puentes y peligro a pesos.
- **Tiempo y costo separados:** `tiempo` es el tiempo real; `costo` es el valor con penalización por peligro.
- **Rutas por medio:** GE calcula `pie` y `moto`; GM calcula `convoy`.
- **Puentes:** las conexiones deshabilitadas se filtran desde `Grafo.obtener_vecinos`.
- **Navegación reactiva:** el convoy recalcula en cada vértice y solo recibe el primer corredor.
- **Retroceso:** primero se buscan alternativas; si no existen, se permite volver.
- **Presentación separada:** los servicios no imprimen ni dibujan; la interfaz formatea.
- **Sin librerías de grafos:** no se usa NetworkX ni similares.
- **Unidades:** distancias, velocidades y tiempos se manejan en unidades consistentes; el tiempo se muestra en segundos con dos decimales.

---

## 15. Pendientes técnicos inmediatos

1. Integrar el tiempo y las rutas en Pygame.
2. Implementar la carga de escenarios JSON.
3. Agregar validación global del escenario: exactamente una base, entrada y salida existentes, conectividad GM.
4. Implementar la selección de torres con cobertura y puntuación `S(p)`.
5. Modelar torres, soldados, capacidad y combate.
6. Implementar el reloj lógico y los eventos.
7. Migrar los comentarios a inglés para cumplir la entrega final.
8. Ampliar la documentación y agregar los escenarios JSON de ejemplo.
