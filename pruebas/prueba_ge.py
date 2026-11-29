from modelo.grafos import Grafo, numero_finito

ge = Grafo("GE")
ge.agregar_vertice("A", 1, 1, "base")
ge.agregar_vertice("B", 4, 2, "transito")
ge.agregar_arista("P1", "A", "B", "puente", {"pie": 5, "moto": 2},
                  resistencia_maxima=2)

print("Desde A:", ge.obtener_vecinos("A"))

se_cayo = ge.finalizar_cruce_moto("P1")
print("Primer cruce:", se_cayo, ge.conexiones["P1"]["resistencia_actual"])

se_cayo = ge.finalizar_cruce_moto("P1")
print("Segundo cruce:", se_cayo, ge.conexiones["P1"]["resistencia_actual"])

print("Conexiones desde A:", ge.obtener_vecinos("A"))
print("Opciones a pie desde B:", ge.obtener_vecinos("B", "pie"))

ge.finalizar_reparacion("P1")
print("Opciones a pie desde B tras reparar:", ge.obtener_vecinos("B", "pie"))