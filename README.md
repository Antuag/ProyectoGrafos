# ProyectoGrafos

Proyecto del curso **Estructuras de Datos**: simulación de la defensa de un corredor estratégico con dos grafos independientes, **GE** (red elevada de caminos, puentes y posiciones defensivas) y **GM** (laberinto inferior por el que avanza el convoy enemigo).

El estado actual corresponde al corte de trabajo **“Hacer correr la partida” (30 nov – 3 dic)**: además del núcleo de Dijkstra, el servicio de rutas, el peligro y la navegación reactiva del convoy, ya funcionan el reloj lógico, la cola de eventos, el presupuesto, las compras, las llegadas, los ataques, las recompensas y el snapshot para la interfaz.

> Este repositorio todavía **no contiene la entrega final completa**. La sección [Estado frente al proyecto](#estado-frente-al-proyecto) detalla qué está implementado y qué falta. En particular, la verificación de finales corresponde al corte del 4–6 dic y todavía no está implementada.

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
- Correr la partida con un **reloj lógico en segundos**.
- Ordenar los eventos por **tiempo, prioridad y secuencia**.
- Administrar **dinero disponible, reservado y gastado**.
- Comprar soldados con reserva y confirmación de dinero.
- Mantener el **HP individual** de cada máquina enemiga.
- Compartir una **única posición** entre todas las máquinas vivas.
- Programar **llegadas del convoy** a vértices y a la salida.
- Ejecutar **ataques periódicos** de los soldados en torres.
- Pagar **recompensas una sola vez** por cada máquina eliminada.
- Entregar a la interfaz un **snapshot** completo del estado.
- Exponer a Melisa las operaciones de presupuesto y reloj.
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
│   ├── numeros.py                  # Validación de números finitos
│   ├── entidades.py                # Defensor
│   ├── peligro.py                  # Cálculo de peligro y pesos
│   ├── catalogo.py                 # Costos, HP, daño, alcance y frecuencias
│   ├── presupuesto.py              # Dinero, reservas e historial
│   ├── unidades.py                 # Maquina, Convoy, Torre y Soldado
│   ├── combate.py                  # Alcance, objetivos y ataques
│   └── cargador.py                 # Vacío: carga JSON pendiente
├── servicios/
│   ├── __init__.py
│   ├── rutas.py                    # Servicio de rutas
│   └── convoy.py                   # Navegación reactiva del convoy
├── simulacion/
│   ├── __init__.py
│   ├── reloj.py                    # Reloj lógico en segundos
│   ├── eventos.py                  # Cola de eventos por tiempo
│   ├── estado.py                   # Snapshot para la interfaz
│   └── partida.py                  # Motor de la partida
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
│   ├── test_formato.py
│   ├── test_reloj.py
│   ├── test_eventos.py
│   ├── test_presupuesto.py
│   ├── test_unidades.py
│   ├── test_combate.py
│   └── test_partida.py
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
  ├── simulacion/partida.py
  │        ├── simulacion/reloj.py
  │        ├── simulacion/eventos.py
  │        ├── simulacion/estado.py
  │        ├── modelo/unidades.py
  │        ├── modelo/presupuesto.py
  │        ├── modelo/combate.py
  │        └── servicios/convoy.py
  │                  └── servicios/rutas.py
  │                            └── algoritmos/dijkstra.py
  │
  └── modelo/
           ├── grafos.py
           ├── catalogo.py
           ├── entidades.py
           └── peligro.py
```

Reglas de dependencia:

- `algoritmos/dijkstra.py` **no conoce** `Grafo`, puentes, peligro, interfaz ni Pygame.
- `servicios/rutas.py` consume Dijkstra y traduce el grafo a pesos.
- `servicios/convoy.py` consume el servicio de rutas, no Dijkstra directamente.
- `simulacion/partida.py` coordina el reloj, los eventos, el presupuesto, las unidades, el combate y el servicio de convoy.
- `modelo/` guarda el dominio compartido; no imprime ni dibuja.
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

> La integración con Pygame todavía no dibuja estos datos en el mapa. El tiempo ya está disponible en `ResultadoRuta.tiempo` y en el formateador. Para la partida, la interfaz consume `MotorPartida.snapshot()`.

---

## 9. Simulación de la partida (30 nov – 3 dic)

Este corte agrega una capa de simulación sobre las rutas. El motor no dibuja: coordina el tiempo y entrega datos.

```text
simulacion/partida.py
    ├── simulacion/reloj.py
    ├── simulacion/eventos.py
    ├── simulacion/estado.py
    ├── modelo/unidades.py
    ├── modelo/presupuesto.py
    ├── modelo/combate.py
    └── servicios/convoy.py
```

### 9.1 `simulacion/reloj.py`

```python
class Reloj:
    def __init__(self, tiempo_inicial=0.0): ...
    @property
    def tiempo(self): ...
    def avanzar_a(self, nuevo_tiempo): ...
```

- El tiempo se maneja en segundos.
- El reloj solo avanza.
- Rechaza tiempos negativos, infinitos o booleanos.
- Un intento de retroceder lanza `ValueError`.

### 9.2 `simulacion/eventos.py`

```python
class Evento(NamedTuple):
    tiempo: float
    prioridad: int
    secuencia: int
    tipo: str
    datos: dict | None

class ColaEventos:
    def programar(self, tiempo, tipo, datos=None, prioridad=..., tiempo_actual=None): ...
    def cima(self): ...
    def siguiente(self): ...
    def vacia(self): ...
```

Orden interno:

```text
(tiempo, prioridad, secuencia)
```

La secuencia es única y evita empates indeterminados.

Prioridades del corte:

| Prioridad | Constante | Evento |
|---|---|---|
| 0 | `PRIORIDAD_ATAQUE` | Ataque |
| 1 | `PRIORIDAD_LLEGADA` | Llegada del convoy |
| 2 | `PRIORIDAD_SALIDA` | Salida |
| 3 | `PRIORIDAD_COMPRA` | Compra |
| 4 | `PRIORIDAD_TIEMPO` | Límite de tiempo |
| 5 | `PRIORIDAD_EXTERNO` | Evento de Antonio o Melisa |

La cola rechaza eventos programados en el pasado.

### 9.3 `modelo/presupuesto.py`

```python
class Presupuesto:
    def reservar(self, monto, motivo, referencia=None, tiempo=None): ...
    def confirmar(self, id_reserva, tiempo=None): ...
    def liberar(self, id_reserva, tiempo=None): ...
    def ingresar(self, monto, motivo, tiempo=None, referencia=None): ...
    def estado(self): ...
```

Reglas:

- `disponible` y `reservado` siempre están separados.
- Una reserva descuenta del disponible.
- Confirmar convierte la reserva en gasto.
- Liberar devuelve el dinero al disponible.
- Las recompensas entran con `ingresar`.
- Nunca se permite saldo negativo.
- Cada movimiento queda en el historial con tiempo, tipo, monto, saldos, motivo y referencia.

Melisa usa esta misma API para autorizar dinero, mientras su reserva de plazas sigue siendo responsabilidad de ella.

### 9.4 `modelo/catalogo.py`

Los valores numéricos están fuera de la lógica:

- costo de cada tipo de soldado;
- daño, alcance base y frecuencia;
- HP y recompensa de cada tipo de máquina;
- `BETA_ALTURA`;
- `LIMITE_TIEMPO`.

Valores provisionales actuales:

| Soldado | Costo | Daño | Alcance | Frecuencia |
|---|---:|---:|---:|---:|
| Infantería | 100 | 10 | 5 | 1.0 |
| Francotirador | 300 | 50 | 20 | 0.5 |
| Artillero | 500 | 100 | 15 | 0.2 |

| Máquina | HP | Recompensa |
|---|---:|---:|
| Tanque | 200 | 150 |
| Camión | 100 | 100 |
| Soldado robot | 50 | 50 |

Cuando el enunciado fije la tabla oficial, solo se ajusta este archivo.

### 9.5 `modelo/unidades.py`

- `Maquina`: ID, tipo, HP máximo, HP actual, recompensa y estado vivo.
  - `recibir_dano(dano)` devuelve `True` solo la primera vez que muere.
- `Convoy`: lista de máquinas y **una sola posición** compartida.
  - `iniciar_tramo`, `terminar_tramo` y `posicion_en(tiempo, grafo)`.
  - `posicion_en` interpola x, y y progreso dentro de un corredor.
- `Torre`: vértice, altura, capacidad y soldados.
  - `agregar` devuelve `False` si está llena.
- `Soldado`: tipo, daño, alcance base, frecuencia y torre asignada.

Ninguna máquina guarda su propia posición: todas las vivas usan la del convoy.

### 9.6 `modelo/combate.py`

```python
def alcance_efectivo(soldado, torre, beta=0.0): ...
def enemigos_en_alcance(convoy, grafo, torre, alcance, tiempo): ...
def seleccionar_objetivo(enemigos): ...
def aplicar_ataque(soldado, torre, convoy, grafo, tiempo, beta=0.0): ...
```

Reglas:

- `Ref = Rbase * (1 + beta * altura)`.
- Infantería y francotirador atacan a la máquina viva con menor HP.
- Empate por ID.
- Artillero daña a todas las vivas en alcance.
- Una máquina muerta no recibe más ataques.
- El ataque usa la posición interpolada del convoy en el instante del evento.
- `aplicar_ataque` devuelve las máquinas que murieron; el motor paga la recompensa.

### 9.7 `simulacion/partida.py`

```python
motor = MotorPartida(
    grafo=gm,
    convoy=convoy,
    torres=[torre],
    presupuesto=presupuesto,
)
motor.programar_compra("infanteria", 0.5)
motor.correr()
estado = motor.snapshot()
```

Métodos principales:

| Método | Qué hace |
|---|---|
| `programar_evento(tiempo, tipo, datos=None, prioridad=None)` | Programa un evento, incluido uno externo |
| `registrar_manejador(tipo, funcion)` | Registra `funcion(motor, evento)` |
| `reservar_dinero(monto, motivo, referencia=None, tiempo=None)` | Reserva dinero para una operación |
| `confirmar_reserva(id_reserva, tiempo=None)` | Convierte la reserva en gasto |
| `liberar_reserva(id_reserva, tiempo=None)` | Devuelve la reserva al disponible |
| `comprar_soldado(tipo, tiempo=None, torre=None)` | Reserva, confirma, crea y opcionalmente ubica al soldado |
| `programar_compra(tipo, tiempo, torre=None)` | Programa una compra como evento |
| `incorporar_soldado(soldado, torre, tiempo=None)` | Ubica al soldado y programa sus ataques |
| `agregar_torre(torre)` | Agrega una torre durante la partida |
| `iniciar()` | Programa el límite, los ataques y el primer tramo |
| `ejecutar(max_eventos=10000, hasta=None)` | Procesa la cola |
| `correr(hasta=None)` | Inicia y ejecuta |
| `snapshot()` | Devuelve `EstadoPartida` para la interfaz |

Flujo del convoy:

1. En la entrada se calcula la ruta con `ServicioConvoy`.
2. Se toma el primer corredor.
3. Se programa la llegada en `tiempo + tiempo_del_tramo`.
4. Al llegar, se actualiza la posición y se registra el evento.
5. Si es la salida, el motor se detiene con motivo `"en la salida"`.
6. Si no, se recalcula la ruta y se repite.

No se recalcula a mitad de corredor.

Flujo de ataques:

1. Cada soldado en torre programa un ataque en `1 / frecuencia`.
2. Al ejecutarse, se calcula su alcance efectivo.
3. Se buscan enemigos vivos en alcance.
4. Se aplica el daño.
5. Cada baja paga su recompensa una sola vez.
6. Se reprograma el siguiente ataque si la partida sigue activa.

Cierre de este corte:

- El motor se detiene si llega a la salida, si no quedan máquinas, si no hay ruta o si se alcanza el límite.
- `resultado` queda en `None`: **no se declara ganador ni perdedor**.
- `motivo_cierre` explica la causa.
- La verificación de finales y desempates queda para el corte del 4–6 dic.

### 9.8 Datos para Antonio y Melisa

Antonio consume:

```python
estado = motor.snapshot()
```

`EstadoPartida` contiene:

- `tiempo`;
- `convoy`: posición, vértice, origen, destino, progreso, x, y y tramo;
- `maquinas`: ID, tipo, HP actual, HP máximo, recompensa y viva;
- `torres`: vértice, altura, capacidad, ocupación y soldados;
- `presupuesto`: disponible, reservado, gastado y total;
- `resultado`;
- `ultimos_eventos`;
- `motivo_cierre`.

Antonio también puede programar eventos sin tocar el motor:

```python
motor.programar_evento(
    12.5,
    "REPARACION_PUENTE",
    {"puente": "P1"},
)
```

Melisa consume:

```python
motor.reloj.tiempo
motor.reservar_dinero(...)
motor.confirmar_reserva(...)
motor.liberar_reserva(...)
motor.programar_evento(...)
```

### 9.9 Salida de la demostración

`python main.py` incluye una partida corta:

```text
Partida 30 nov - 3 dic
Tiempo final: 10.00 s
Motivo de cierre: sin maquinas
Convoy: I (6.00, 5.60), progreso=0.7
Máquinas:
  M1 (tanque): 0/200 HP
  M2 (camion): 0/100 HP
Presupuesto:
  disponible=1150.00, gastado=100.00, reservado=0.00
Eventos:
  t=0.00 TRAMO: Convoy sale de E hacia I
  t=0.50 COMPRA: Soldado S1 (infanteria) comprado por 100.00
  t=3.00 LLEGADA: Convoy llegó a I
  t=3.00 TRAMO: Convoy sale de I hacia S
  t=5.00 ATAQUE: A1 atacó desde T1
  t=5.00 BAJA: M2 eliminada; recompensa 100.00
  t=10.00 ATAQUE: A1 atacó desde T1
  t=10.00 BAJA: M1 eliminada; recompensa 150.00
  t=10.00 FIN: sin maquinas
```

---

## 10. Algoritmos existentes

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

## 11. Ejecución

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
- simulación del convoy y tiempo total;
- partida con reloj, compra, llegadas, ataques, HP, recompensas y snapshot.

### Pruebas automáticas

```powershell
python -m unittest discover -s pruebas -t . -v
```

Resultado esperado:

```text
Ran 94 tests in 0.003s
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

## 12. Uso desde código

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

### Presupuesto y compras

```python
from modelo.presupuesto import Presupuesto

presupuesto = Presupuesto(1000)
id_reserva = presupuesto.reservar(500, "Vuelo", referencia="OPERACION-1")
presupuesto.confirmar(id_reserva)
presupuesto.ingresar(150, "Recompensa por M1")

print(presupuesto.estado())
```

### Correr una partida

```python
from modelo.grafos import Grafo
from modelo.presupuesto import Presupuesto
from modelo.unidades import Convoy, Maquina, Soldado, Torre
from simulacion.partida import MotorPartida

gm = Grafo("GM")
gm.agregar_vertice("E", 0, 0, "entrada")
gm.agregar_vertice("I", 6, 0, "interseccion")
gm.agregar_vertice("S", 6, 8, "salida")
gm.agregar_corredor("C1", "E", "I", longitud=6, velocidad=2)
gm.agregar_corredor("C2", "I", "S", longitud=20, velocidad=2)

torre = Torre(
    "T1",
    "I",
    altura=2,
    capacidad=3,
    soldados=[Soldado.desde_tipo("A1", "artillero")],
)
convoy = Convoy(
    [
        Maquina.desde_tipo("M1", "tanque"),
        Maquina.desde_tipo("M2", "camion"),
    ],
    "E",
)

motor = MotorPartida(
    gm,
    convoy,
    torres=[torre],
    presupuesto=Presupuesto(1000),
)
motor.programar_compra("infanteria", 0.5)
motor.correr()

estado = motor.snapshot()
print(estado.tiempo, estado.motivo_cierre)
print(estado.presupuesto)
```

---

## 13. Pruebas incluidas

| Archivo | Cobertura |
|---|---|
| `test_dijkstra.py` | Ruta mínima, inicio igual a fin, vértice inalcanzable, pesos negativos o infinitos |
| `test_peligro.py` | Punto medio, tasa de daño, `P(e)`, `w(e)`, defensores fuera de alcance, sin defensores |
| `test_rutas.py` | Ruta inicial GM, rutas GE por medio, estado de puente, destrucción y reparación, peligro, tiempo vs costo, vértices inválidos |
| `test_convoy.py` | Ruta normal, primera salida alternativa, retroceso permitido, avance, simulación, salida, sin ruta |
| `test_formato.py` | Tiempo de viaje, estado de puente y mensaje sin ruta |
| `test_reloj.py` | Inicio, avance, retroceso rechazado y valores inválidos |
| `test_eventos.py` | Orden por tiempo, prioridad y secuencia; eventos pasados rechazados |
| `test_presupuesto.py` | Reserva, confirmación, liberación, ingreso, historial y saldo no negativo |
| `test_unidades.py` | HP, muerte única, torres, capacidad, posición compartida e interpolación |
| `test_combate.py` | Alcance efectivo, menor HP, empate por ID, artillero en área y fuera de alcance |
| `test_partida.py` | Llegadas, ataques antes de salida, recompensas, compras, snapshot y límite de tiempo |

Total: **94 pruebas**.

---

## 14. Estado frente al proyecto

| Sección del PDF | Estado actual |
|---|---|
| 3. Representación de GE y GM | Implementada en lo esencial |
| 4. Selección de torres y cobertura | No implementada |
| 5. Soldados, combate y torres | Base implementada: HP, daño, alcance, frecuencia y ataques. Falta la selección y el transporte de soldados |
| 6. Convoy, peligro y navegación reactiva | Peligro, navegación, llegadas, ataques y recompensas implementados |
| 7. Transporte terrestre y búsqueda de caminos | Dijkstra, presupuesto y compras implementados; falta el transporte |
| 8. Puentes dinámicos | Destrucción y reparación básicas; falta reconstrucción temporizada con personas |
| 9. Transporte aéreo | No implementado |
| 10. Presupuesto y recursos | Implementado: disponible, reservado, gastado e historial |
| 11. Reloj lógico y eventos | Implementado: reloj, cola de eventos y motor de partida |
| 12. Persistencia JSON | `modelo/cargador.py` está vacío |
| 13. Interfaz Pygame integrada | No implementada; el motor ya entrega `snapshot()` |
| 14. Entregables y documentación | Parcial; falta documentación completa, escenarios JSON, video y comentarios en inglés |

### Fuera del alcance de este corte

- Selección de torres y cobertura.
- Combate completo con todas las reglas de torres.
- Reserva de plazas en torres (responsabilidad de Melisa).
- Transporte terrestre y aéreo completo.
- Reconstrucción temporizada de puentes.
- Verificación de finales y desempates (corte del 4–6 dic).
- Carga de escenarios JSON.
- Dibujo del tiempo dentro de una ventana Pygame.
- Manual de usuario y manual técnico.

---

## 15. Decisiones de diseño

- **Dijkstra separado del modelo:** el núcleo recibe solo una función de vecinos con pesos. Esto permite probarlo sin grafos del proyecto.
- **Servicio de rutas como adaptador:** traduce medio, puentes y peligro a pesos.
- **Tiempo y costo separados:** `tiempo` es el tiempo real; `costo` es el valor con penalización por peligro.
- **Rutas por medio:** GE calcula `pie` y `moto`; GM calcula `convoy`.
- **Puentes:** las conexiones deshabilitadas se filtran desde `Grafo.obtener_vecinos`.
- **Navegación reactiva:** el convoy recalcula en cada vértice y solo recibe el primer corredor.
- **Retroceso:** primero se buscan alternativas; si no existen, se permite volver.
- **Presentación separada:** los servicios no imprimen ni dibujan; la interfaz formatea.
- **Simulación separada:** el motor no importa Pygame; la interfaz consume `snapshot()`.
- **Reloj y cola de eventos:** el orden es tiempo, prioridad y secuencia. Así los ataques se resuelven antes que la salida y el límite.
- **Dinero reservado:** una compra reserva, confirma y solo entonces crea al soldado. Melisa usa la misma API para autorizar gastos.
- **HP por máquina, posición por convoy:** cada máquina conserva su daño, pero todas las vivas comparten la posición del convoy.
- **Recompensa en la muerte:** `recibir_dano` devuelve `True` solo la primera vez, así la recompensa se paga una sola vez.
- **Catálogo externo:** costos, HP, daño y frecuencias viven en `modelo/catalogo.py` y no en la lógica.
- **Finales pendientes:** el motor se detiene y deja `resultado=None`; no declara ganador ni perdedor en este corte.
- **Sin librerías de grafos:** no se usa NetworkX ni similares.
- **Unidades:** distancias, velocidades y tiempos se manejan en unidades consistentes; el tiempo se muestra en segundos con dos decimales.

---

## 16. Pendientes técnicos inmediatos

1. Verificar los finales del corte 4–6 dic: eliminación total, llegada viva, resistencia hasta 300 s y desempates.
2. Integrar el snapshot y las rutas en Pygame.
3. Implementar la carga de escenarios JSON.
4. Agregar validación global del escenario: exactamente una base, entrada y salida existentes, conectividad GM.
5. Implementar la selección de torres con cobertura y puntuación `S(p)`.
6. Completar el transporte de soldados y las reservas de plazas con Melisa.
7. Programar la reparación temporizada de puentes con Antonio.
8. Migrar los comentarios a inglés para cumplir la entrega final.
9. Ampliar la documentación y agregar los escenarios JSON de ejemplo.
