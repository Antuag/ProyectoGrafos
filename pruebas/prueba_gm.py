from modelo.grafos import Grafo

gm = Grafo("GM")

gm.agregar_vertice("E", 0, 0, "entrada")
gm.agregar_vertice("I", 6, 0, "interseccion")

gm.agregar_corredor("C1", "E", "I", longitud=6, velocidad=2)

print("Conexiones desde E:", gm.obtener_vecinos("E"))
print("Conexiones desde I:", gm.obtener_vecinos("I"))
print("Tiempos desde E:", gm.obtener_vecinos("E", "convoy"))




gm.agregar_vertice("S", 6, 8, "salida")
gm.agregar_corredor("C2", "I", "S", longitud=8, velocidad=2)

print("Desde la entrada:", gm.obtener_vecinos("E", "convoy"))
print("Desde la intersección:", gm.obtener_vecinos("I", "convoy"))
print("Desde la salida:", gm.obtener_vecinos("S", "convoy"))




gm.agregar_corredor("C3", "E", "S", longitud=10, velocidad=1)

print("Corredores desde E:", gm.obtener_vecinos("E"))
print("Tiempos desde E:", gm.obtener_vecinos("E", "convoy"))

desde_e = gm.obtener_vecinos("E", "convoy")
desde_i = gm.obtener_vecinos("I", "convoy")

print("Tiempo directo de E a S:", desde_e["S"])
print("Tiempo pasando por I:", desde_e["I"] + desde_i["S"])