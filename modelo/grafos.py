from math import isfinite


def numero_finito(valor):
    # Coordinates and travel times must be finite.
    # Integers and finite floating-point numbers are accepted.
    if type(valor) == int:
        return True
    if type(valor) == float:
        return isfinite(valor)
    return False


class Grafo:
    def __init__(self, red):
        # Separate dictionaries keep GE and GM independent.
        if red not in ("GE", "GM"):
            raise ValueError("El nombre del grafo debe ser GE o GM")
        self.red = red
        # Look up position data by vertex ID.
        self.posiciones = {}
        # Each neighbor entry stores the ID of its connecting edge.
        self.adyacencia = {}
        # The record for each edge contains its availability and travel data.
        self.conexiones = {}

    def buscar_vertice(self, id_n):
        # A vertex exists as soon as its adjacency entry is created.
        return id_n in self.adyacencia

    def obtener_vertices(self):
        # Return the vertex IDs as a list.
        return list(self.posiciones)

    def agregar_vertice(self, id_n, x, y, tipo, radio=None, altura=0):
        # Validate the data before inserting the vertex. Return False on failure.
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
        # Enforce one base, one entrance and one exit per relevant graph.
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

        # Store the position. Connections will populate its neighbors.
        self.posiciones[id_n] = posicion
        self.adyacencia[id_n] = {}
        return True

    def _guardar_conexion(self, id_arista, origen, destino, conexion):
        # Record the connection in both directions for either graph.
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

        # Store each edge once and look up the same ID in both directions.
        self.conexiones[id_arista] = conexion
        self.adyacencia[origen][destino] = id_arista
        self.adyacencia[destino][origen] = id_arista
        return True

    def agregar_arista(self, id_arista, origen, destino, tipo, tiempos,
                       resistencia_maxima=None, resistencia_actual=None):
        # Add a road or bridge to GE. Return True after inserting the edge.
        if self.red != "GE" or tipo not in ("camino", "puente"):
            print("Este método agrega caminos y puentes a GE")
            return False
        if not isinstance(tiempos, dict) or not tiempos:
            print("Indica los tiempos permitidos, por ejemplo {'pie': 5}")
            return False
        # Check the travel time for each permitted mode.
        for medio, tiempo in tiempos.items():
            if medio not in ("pie", "moto"):
                print("Medio desconocido:", medio)
                return False
            if not numero_finito(tiempo) or tiempo <= 0:
                print("El tiempo debe ser positivo")
                return False

        # Copy the travel times so later edits to the source dictionary have no effect.
        conexion = {"tipo": tipo, "tiempos": tiempos.copy()}
        if tipo == "puente":
            # A bridge starts at maximum durability when the initial value is omitted.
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
        # Store length for coverage and travel time for routing.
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
        # Return an empty dictionary when the source does not exist.
        if not self.buscar_vertice(origen):
            return {}
        # Without a travel mode, include every connection for drawing.
        if medio is None:
            return self.adyacencia[origen].copy()

        vecinos = {}
        # Look up the edge connecting the source to each neighbor.
        for vecino, id_arista in self.adyacencia[origen].items():
            conexion = self.conexiones[id_arista]
            if conexion["habilitada"] and medio in conexion["tiempos"]:
                # Include the travel time for open edges that allow the requested mode.
                vecinos[vecino] = conexion["tiempos"][medio]
        return vecinos

    def finalizar_cruce_moto(self, id_arista):
        # Return True if the bridge collapsed at the end of this crossing.
        if id_arista not in self.conexiones:
            return False
        puente = self.conexiones[id_arista]
        if puente["tipo"] != "puente" or "moto" not in puente["tiempos"]:
            return False
        if puente["resistencia_actual"] == 0:
            return False

        # Deduct one point per completed motorcycle crossing, regardless of passenger count.
        puente["resistencia_actual"] -= 1
        if puente["resistencia_actual"] == 0:
            puente["habilitada"] = False
            return True
        return False

    def finalizar_reparacion(self, id_arista):
        # Return True if the repair reopened a collapsed bridge.
        if id_arista not in self.conexiones:
            return False
        puente = self.conexiones[id_arista]
        if puente["tipo"] != "puente" or puente["habilitada"]:
            return False

        # Restore maximum durability and reopen the same bridge in both directions.
        puente["resistencia_actual"] = puente["resistencia_maxima"]
        puente["habilitada"] = True
        return True
