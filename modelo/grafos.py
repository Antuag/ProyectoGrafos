from math import isfinite


def numero_finito(valor):
    # Las coordenadas y los tiempos deben ser números finitos.
    # Aceptamos enteros y decimales. Un decimal infinito o NaN se rechaza.
    if type(valor) == int:
        return True
    if type(valor) == float:
        return isfinite(valor)
    return False


class Grafo:
    def __init__(self, red):
        # Cada grafo tiene sus propios diccionarios. Así GE y GM se pueden construir por separado.
        if red not in ("GE", "GM"):
            raise ValueError("El nombre del grafo debe ser GE o GM")
        self.red = red
        # Con el ID del vértice consultamos sus datos. Por ejemplo, posiciones["A"]["x"] da su coordenada x.
        self.posiciones = {}
        # Desde A buscamos al vecino B. adyacencia["A"]["B"] indica qué arista los conecta.
        self.adyacencia = {}
        # Con el ID de la arista consultamos su ficha. conexiones["P1"]["habilitada"] indica si podemos cruzar.
        self.conexiones = {}

    def buscar_vertice(self, id_n):
        # Buscamos el ID entre las claves. Un vértice recién agregado ya existe aunque tenga cero vecinos.
        return id_n in self.adyacencia

    def obtener_vertices(self):
        # Al convertir el diccionario en lista obtenemos sus claves, que son los IDs de los vértices.
        return list(self.posiciones)

    def agregar_vertice(self, id_n, x, y, tipo, radio=None, altura=0):
        # Revisamos los datos antes de insertar. Si algo falla, devolvemos False sin agregar el vértice.
        if not isinstance(id_n, str) or not id_n.strip():
            print("El vértice necesita un ID de texto")
            return False
        if self.buscar_vertice(id_n):
            print("Ese vértice ya existe")
            return False
        if not numero_finito(x) or not numero_finito(y):
            print("Las coordenadas deben ser números finitos")
            return False

        if self.red == "GE":
            tipos = ("base", "candidato", "transito", "helipuerto")
            if x <= 0 or y <= 0:
                print("Las coordenadas de GE deben ser positivas")
                return False
        else:
            tipos = ("entrada", "salida", "interseccion")

        if tipo not in tipos:
            print("Tipo de posición inválido para", self.red)
            return False
        # Recorremos las posiciones para evitar que se repita la base, la entrada o la salida.
        if tipo in ("base", "entrada", "salida"):
            for posicion in self.posiciones.values():
                if posicion["tipo"] == tipo:
                    print("Ya existe una posición de tipo", tipo)
                    return False

        posicion = {"x": x, "y": y, "tipo": tipo}
        if tipo == "candidato":
            if not numero_finito(radio) or radio < 0:
                print("El candidato necesita un radio mayor o igual a cero")
                return False
            if not numero_finito(altura) or altura < 0:
                print("La altura debe ser mayor o igual a cero")
                return False
            posicion["radio"] = radio
            posicion["altura"] = altura

        # Guardamos la posición. Sus vecinos se irán agregando cuando creemos conexiones.
        self.posiciones[id_n] = posicion
        self.adyacencia[id_n] = {}
        return True

    def _guardar_conexion(self, id_arista, origen, destino, conexion):
        # GE y GM usan este método para registrar una conexión en ambos sentidos.
        if not isinstance(id_arista, str) or not id_arista.strip():
            print("La conexión necesita un ID de texto")
            return False
        if id_arista in self.conexiones:
            print("Ese ID de conexión ya existe")
            return False
        if not self.buscar_vertice(origen) or not self.buscar_vertice(destino):
            print("El origen y el destino deben existir")
            return False
        if origen == destino or destino in self.adyacencia[origen]:
            print("Los extremos deben ser distintos y no estar ya conectados")
            return False

        conexion["origen"] = origen
        conexion["destino"] = destino
        conexion["habilitada"] = True

        # Guardamos P1 una sola vez. Tanto de A hacia B como de B hacia A se consulta ese mismo ID.
        self.conexiones[id_arista] = conexion
        self.adyacencia[origen][destino] = id_arista
        self.adyacencia[destino][origen] = id_arista
        return True

    def agregar_arista(self, id_arista, origen, destino, tipo, tiempos,
                       resistencia_maxima=None, resistencia_actual=None):
        # Agregamos un camino o un puente a GE. Devolvemos True si la arista quedó guardada.
        if self.red != "GE" or tipo not in ("camino", "puente"):
            print("Este método agrega caminos y puentes a GE")
            return False
        if not isinstance(tiempos, dict) or not tiempos:
            print("Indica los tiempos permitidos, por ejemplo {'pie': 5}")
            return False
        # Si tiempos contiene {"pie": 5}, en esa vuelta medio vale "pie" y tiempo vale 5.
        for medio, tiempo in tiempos.items():
            if medio not in ("pie", "moto"):
                print("Medio desconocido:", medio)
                return False
            if not numero_finito(tiempo) or tiempo <= 0:
                print("El tiempo debe ser positivo")
                return False

        # Copiamos los tiempos para que la arista conserve sus valores si luego cambia el diccionario original.
        conexion = {"tipo": tipo, "tiempos": tiempos.copy()}
        if tipo == "puente":
            # Si se omite la resistencia inicial, el puente empieza con la máxima.
            if resistencia_actual is None:
                resistencia_actual = resistencia_maxima
            if type(resistencia_maxima) != int or type(resistencia_actual) != int:
                print("El puente necesita resistencias enteras")
                return False
            if resistencia_actual <= 0 or resistencia_actual > resistencia_maxima:
                print("La resistencia inicial debe estar entre 1 y la máxima")
                return False
            conexion["resistencia_maxima"] = resistencia_maxima
            conexion["resistencia_actual"] = resistencia_actual
        elif resistencia_maxima is not None or resistencia_actual is not None:
            print("Solo los puentes tienen resistencia")
            return False

        return self._guardar_conexion(id_arista, origen, destino, conexion)

    def agregar_corredor(self, id_arista, origen, destino, longitud, velocidad):
        # Guardamos la longitud para calcular cobertura y el tiempo de recorrido para buscar rutas.
        if self.red != "GM":
            print("Los corredores pertenecen a GM")
            return False
        if not numero_finito(longitud) or longitud <= 0:
            print("La longitud debe ser positiva")
            return False
        if not numero_finito(velocidad) or velocidad <= 0:
            print("La velocidad debe ser positiva")
            return False

        conexion = {
            "tipo": "corredor",
            "longitud": longitud,
            "velocidad": velocidad,
            "tiempos": {"convoy": longitud / velocidad}
        }
        return self._guardar_conexion(id_arista, origen, destino, conexion)

    def obtener_vecinos(self, origen, medio=None):
        # Si el origen no existe, devolvemos un diccionario vacío.
        if not self.buscar_vertice(origen):
            return {}
        # Sin indicar un medio, obtenemos todas las conexiones para dibujarlas, incluso los puentes caídos.
        if medio is None:
            return self.adyacencia[origen].copy()

        vecinos = {}
        # Recorremos los vecinos del origen. En una vuelta, vecino puede valer "B" e id_arista, "P1".
        for vecino, id_arista in self.adyacencia[origen].items():
            conexion = self.conexiones[id_arista]
            if conexion["habilitada"] and medio in conexion["tiempos"]:
                # Guardamos el tiempo hasta B solo si la conexión está habilitada y permite el medio solicitado.
                vecinos[vecino] = conexion["tiempos"][medio]
        return vecinos

    def finalizar_cruce_moto(self, id_arista):
        # True significa que el puente se cayó justo al terminar este cruce.
        if id_arista not in self.conexiones:
            return False
        puente = self.conexiones[id_arista]
        if puente["tipo"] != "puente" or "moto" not in puente["tiempos"]:
            return False
        if puente["resistencia_actual"] == 0:
            return False

        # Descontamos un punto por moto que termina el cruce, aunque lleve dos personas.
        puente["resistencia_actual"] -= 1
        if puente["resistencia_actual"] == 0:
            puente["habilitada"] = False
            return True
        return False

    def finalizar_reparacion(self, id_arista):
        # Devolvemos True si la reparación volvió a habilitar un puente caído.
        if id_arista not in self.conexiones:
            return False
        puente = self.conexiones[id_arista]
        if puente["tipo"] != "puente" or puente["habilitada"]:
            return False

        # Recuperamos la resistencia máxima y habilitamos el mismo puente para ambos sentidos.
        puente["resistencia_actual"] = puente["resistencia_maxima"]
        puente["habilitada"] = True
        return True
