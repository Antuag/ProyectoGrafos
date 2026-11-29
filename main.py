from modelo.grafos import Grafo
from algoritmos.recorridos_y_prim import Prim

ge = Grafo("GE")
ge.agregar_vertice("B", 1, 1, "base")
ge.agregar_vertice("A", 3, 1, "transito")
ge.agregar_arista("BA", "B", "A", "camino", {"pie": 2})

arbol, distancia = Prim(ge, "B")
print(arbol)       # [('B', 'A', 2)]
print(distancia)   # {'B': 0, 'A': 2}