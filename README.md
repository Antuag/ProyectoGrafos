# Operación P-Tardo

Juego de estrategia en Python y Pygame para el proyecto de Estructuras de Datos. Tu objetivo es impedir que una máquina viva alcance la salida del laberinto. Ganas si eliminas el convoy o resistes 300 segundos. Pierdes si una máquina viva llega a la salida.

## Instalación y arranque

Usa **Python 3.12** con **Tkinter**, que el juego usa para abrir archivos JSON. En Windows, Tkinter viene incluido con la instalación estándar de Python.

Descarga o clona el repositorio completo. Abre PowerShell en la carpeta donde está `main.py` y ejecuta:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install pygame==2.6.1
.\.venv\Scripts\python.exe main.py
```

El primer comando crea el entorno virtual y el segundo instala Pygame. Para abrir el juego otra vez, basta con ejecutar el último comando. Si Windows reconoce `py` en lugar de `python`, puedes crear el entorno con `py -3.12 -m venv .venv`.

## Cómo jugar

1. **Elige un escenario.** El menú muestra los archivos de [`escenarios/`](escenarios/). Puedes elegir uno de la lista o pulsar **Abrir otro JSON**. En la vista previa, cambia entre **Elevado · GE** y **Laberinto · GM** para inspeccionar los mapas antes de pulsar **Iniciar partida**.
2. **Compra soldados en Base.** En **GE → Órdenes**, selecciona **Infantería**, **Francotirador** o **Artillero** y confirma con **Comprar**. Cada clic en **Comprar** recluta una unidad.
3. **Despliega la defensa.** Elige el origen, marca los soldados, selecciona el transporte y haz clic en el destino. Revisa el tiempo estimado y pulsa **Enviar soldados**. El traslado terrestre permite terminar en Base o en una torre construida. Las torres admiten hasta tres soldados, contando las plazas reservadas.
4. **Consulta rutas.** En **GE → Consultar ruta**, elige dos puntos para comparar los caminos a pie y en moto. Con **Preparar a pie** o **Preparar moto** puedes pasar la ruta a Órdenes y confirmar el envío allí. En GM, la consulta muestra la ruta del convoy, su tiempo, su peligro y su costo.
5. **Repara puentes caídos.** Una moto desgasta el puente al terminar de cruzarlo. Si cae, pulsa **Reparar**, elige el puente y el extremo desde el que trabajarán los soldados. Marca la cantidad solicitada y pulsa **Confirmar reparación**. El mapa muestra el tiempo restante.
6. **Sigue la partida.** Usa **GM → Convoy** para ver la vida de cada máquina. **Registro** muestra compras, traslados, cambios de ruta, derrumbes y reparaciones. Puedes mostrar los ataques desde ese panel. Pulsa **Pausa** o **Esc** para detener temporalmente la simulación.

| Transporte | Capacidad y reglas |
|---|---|
| **A pie** | Un soldado por orden. Puede recorrer caminos exclusivos para peatones. |
| **Moto** | Uno o dos soldados juntos. Cada moto que completa un cruce desgasta el puente en un punto. |
| **Helicóptero** | Hasta cuatro soldados. Consume saldo y un uso según el escenario. Si faltan plazas en la torre de destino, reparte los excedentes entre otras torres con espacio o los devuelve a Base. El motor admite un vuelo activo a la vez. |

### Escenarios para empezar

| Escenario | Qué puedes probar |
|---|---|
| [Entrenamiento](escenarios/mapas_prueba.json) | Compra un soldado y envíalo a Mirador. |
| [Operaciones](escenarios/operaciones.json) | Derrumba P1 en moto, consulta el desvío a pie por Cruce, repara el puente y prueba el helicóptero. |
| [Corredor ampliado](escenarios/corredor_ampliado.json) | Inspecciona un mapa más grande con tres torres propuestas, dos puentes y varios ramales del convoy. |
| [Combate y desvío](escenarios/combate_y_desvio.json) | Compara la ruta del convoy con y sin un soldado defendiendo desde Mirador. |
| [Desempate](escenarios/desempate_300.json) | Envía el artillero a Mirador para ver una victoria por eliminación. Si lo dejas en Base, el robot llega a la salida en el segundo 300. |
| [Resistencia](escenarios/resistencia_300.json) | Deja avanzar al tanque para ver la victoria al cumplirse los 300 segundos. |

## Cómo funciona por dentro

- **GE** representa la red elevada que usan los soldados. **GM** representa el laberinto del convoy. Los grafos comparten coordenadas para calcular el alcance de las defensas.
- **Prim** construye el árbol mínimo desde Base usando los tiempos a pie. El juego usa ese árbol para proponer torres según el acceso y la cobertura adicional de los corredores.
- **Dijkstra** busca rutas sobre las conexiones disponibles. En GE usa el tiempo correspondiente a cada transporte. En GM el costo suma el tiempo y la penalización por peligro. El convoy vuelve a calcular su ruta al llegar a cada intersección.
- El **motor** usa un reloj lógico y una cola de eventos para resolver ataques, llegadas y reparaciones. Si coinciden un ataque, una llegada a la salida y el límite de 300 segundos, se resuelven en ese orden. Pygame muestra el estado del motor y recoge las órdenes del jugador.

| Carpeta | Responsabilidad |
|---|---|
| [`algoritmos/`](algoritmos/) y [`servicios/`](servicios/) | Prim, Dijkstra, planificación de torres y decisión de rutas. |
| [`modelo/`](modelo/) y [`simulacion/`](simulacion/) | Carga del JSON, grafos, entidades, combate, presupuesto y motor de eventos. |
| [`interfaz/`](interfaz/) y [`assets/`](assets/) | Pantallas, controles, sprites y fondos. |
| [`escenarios/`](escenarios/) y [`pruebas/`](pruebas/) | Mapas jugables, pruebas automatizadas y demo de consola. |

## Demo y pruebas sin abrir la ventana

La demo ejecuta una partida sin dar órdenes. Imprime las torres propuestas, la ruta inicial, el resultado y los últimos eventos. Por defecto usa `corredor_ampliado.json`. Para elegir otro mapa, pasa su ruta como argumento:

```powershell
.\.venv\Scripts\python.exe -m pruebas.demo_escenario
.\.venv\Scripts\python.exe -m pruebas.demo_escenario escenarios/resistencia_300.json
```

Para verificar las reglas con las pruebas automatizadas:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s pruebas -v
```
