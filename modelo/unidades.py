from modelo import catalogo
from modelo.numeros import no_negativo, numero_finito, positivo


class Maquina:
    """
    Máquina enemiga.

    Conserva su propio HP. La posición no vive aquí: todas las máquinas
    vivas comparten la posición del ``Convoy``.
    """

    def __init__(self, id_maquina, tipo, hp_maximo, recompensa, hp_actual=None):
        if not isinstance(id_maquina, str) or not id_maquina.strip():
            raise ValueError("La máquina necesita un ID de texto")
        if not isinstance(tipo, str) or not tipo.strip():
            raise ValueError("La máquina necesita un tipo")
        if not positivo(hp_maximo):
            raise ValueError("El HP máximo debe ser positivo")
        if not no_negativo(recompensa):
            raise ValueError("La recompensa debe ser finita y no negativa")

        if hp_actual is None:
            hp_actual = hp_maximo
        if not no_negativo(hp_actual) or hp_actual > hp_maximo:
            raise ValueError("El HP actual debe estar entre 0 y el máximo")

        self.id = id_maquina
        self.tipo = tipo
        self.hp_maximo = float(hp_maximo)
        self.hp_actual = float(hp_actual)
        self.recompensa = float(recompensa)

    @classmethod
    def desde_tipo(cls, id_maquina, tipo, hp_actual=None):
        """Crea una máquina con los valores del catálogo."""
        datos = catalogo.datos_maquina(tipo)
        return cls(
            id_maquina=id_maquina,
            tipo=tipo,
            hp_maximo=datos.hp,
            recompensa=datos.recompensa,
            hp_actual=hp_actual,
        )

    @property
    def viva(self):
        return self.hp_actual > 0

    def recibir_dano(self, dano):
        """
        Reduce el HP y devuelve True solo la primera vez que muere.

        Una máquina ya muerta no vuelve a generar recompensa.
        """
        if not no_negativo(dano):
            raise ValueError("El daño debe ser finito y no negativo")
        if not self.viva or dano == 0:
            return False

        self.hp_actual = max(0.0, self.hp_actual - float(dano))
        return self.hp_actual <= 0

    def estado(self):
        return {
            "id": self.id,
            "tipo": self.tipo,
            "hp_actual": self.hp_actual,
            "hp_maximo": self.hp_maximo,
            "recompensa": self.recompensa,
            "viva": self.viva,
        }


class Soldado:
    """Soldado con los datos necesarios para atacar."""

    def __init__(
        self,
        id_soldado,
        tipo,
        dano,
        alcance_base,
        frecuencia,
        torre=None,
    ):
        if not isinstance(id_soldado, str) or not id_soldado.strip():
            raise ValueError("El soldado necesita un ID de texto")
        if not isinstance(tipo, str) or not tipo.strip():
            raise ValueError("El soldado necesita un tipo")
        if not no_negativo(dano):
            raise ValueError("El daño debe ser finito y no negativo")
        if not no_negativo(alcance_base):
            raise ValueError("El alcance debe ser finito y no negativo")
        if not positivo(frecuencia):
            raise ValueError("La frecuencia debe ser positiva")

        self.id = id_soldado
        self.tipo = tipo
        self.dano = float(dano)
        self.alcance_base = float(alcance_base)
        self.frecuencia = float(frecuencia)
        self.torre = torre

    @classmethod
    def desde_tipo(cls, id_soldado, tipo, torre=None):
        """Crea un soldado con los valores del catálogo."""
        datos = catalogo.datos_soldado(tipo)
        return cls(
            id_soldado=id_soldado,
            tipo=tipo,
            dano=datos.dano,
            alcance_base=datos.alcance_base,
            frecuencia=datos.frecuencia,
            torre=torre,
        )

    def estado(self):
        return {
            "id": self.id,
            "tipo": self.tipo,
            "dano": self.dano,
            "alcance_base": self.alcance_base,
            "frecuencia": self.frecuencia,
            "torre": self.torre.id if self.torre is not None else None,
        }


class Torre:
    """Torre que aloja soldados y modifica su alcance con la altura."""

    def __init__(
        self,
        id_torre,
        vertice,
        altura=0.0,
        capacidad=3,
        soldados=None,
        x=None,
        y=None,
    ):
        if not isinstance(id_torre, str) or not id_torre.strip():
            raise ValueError("La torre necesita un ID de texto")
        if not isinstance(vertice, str) or not vertice.strip():
            raise ValueError("La torre necesita un vértice")
        if not no_negativo(altura):
            raise ValueError("La altura debe ser finita y no negativa")
        if type(capacidad) is not int or not 1 <= capacidad <= 3:
            raise ValueError("La capacidad de la torre debe ser un entero entre 1 y 3")
        if x is not None and not numero_finito(x):
            raise ValueError("La coordenada x debe ser finita")
        if y is not None and not numero_finito(y):
            raise ValueError("La coordenada y debe ser finita")

        self.id = id_torre
        self.vertice = vertice
        self.altura = float(altura)
        self.capacidad = capacidad
        self.x = None if x is None else float(x)
        self.y = None if y is None else float(y)
        self.soldados = []
        self._reservas = set()

        iniciales = list(soldados or [])
        if len(iniciales) > capacidad:
            raise ValueError("La torre no puede empezar con más soldados que su capacidad")
        for soldado in iniciales:
            if not self.agregar(soldado):
                raise ValueError("No se pudo agregar un soldado inicial a la torre")

    @property
    def ocupados(self):
        return len(self.soldados)

    @property
    def reservados(self):
        return len(self._reservas)

    @property
    def hay_espacio(self):
        return self.ocupados + self.reservados < self.capacidad

    def reservar_plaza(self, soldado):
        if soldado.torre is self:
            return False
        if not self.puede_recibir(soldado):
            return False
        self._reservas.add(soldado.id)
        return True

    def liberar_plaza(self, soldado):
        self._reservas.discard(soldado.id)

    def puede_recibir(self, soldado):
        return soldado.id in self._reservas or self.hay_espacio

    def agregar(self, soldado):
        """Agrega un soldado. Devuelve False si la torre está llena."""
        if soldado.torre is self:
            return True
        if not self.puede_recibir(soldado):
            return False

        if soldado.torre is not None:
            soldado.torre.quitar(soldado)

        soldado.torre = self
        self.soldados.append(soldado)
        self.liberar_plaza(soldado)
        return True

    def quitar(self, soldado):
        """Saca un soldado de la torre."""
        if soldado in self.soldados:
            self.soldados.remove(soldado)
        if soldado.torre is self:
            soldado.torre = None

    def estado(self):
        return {
            "id": self.id,
            "vertice": self.vertice,
            "x": self.x,
            "y": self.y,
            "altura": self.altura,
            "capacidad": self.capacidad,
            "ocupados": self.ocupados,
            "reservados": self.reservados,
            "soldados": [soldado.id for soldado in self.soldados],
        }


class Convoy:
    """
    Convoy enemigo.

    Guarda todas las máquinas, pero una sola posición compartida. Mientras
    recorre un corredor se interpola su posición para los ataques y el
    dibujo.
    """

    def __init__(self, maquinas, posicion):
        maquinas = list(maquinas)
        if not maquinas:
            raise ValueError("El convoy necesita al menos una máquina")
        if not isinstance(posicion, str) or not posicion.strip():
            raise ValueError("El convoy necesita una posición inicial")

        ids = [maquina.id for maquina in maquinas]
        if len(ids) != len(set(ids)):
            raise ValueError("Las máquinas del convoy deben tener IDs únicos")

        self.maquinas = maquinas
        self.posicion = posicion
        self.anterior = None
        self._tramo = None

    @property
    def en_tramo(self):
        return self._tramo is not None

    @property
    def tramo(self):
        return None if self._tramo is None else dict(self._tramo)

    def vivos(self):
        return [maquina for maquina in self.maquinas if maquina.viva]

    def todos_muertos(self):
        return not self.vivos()

    def buscar_maquina(self, id_maquina):
        for maquina in self.maquinas:
            if maquina.id == id_maquina:
                return maquina
        return None

    def iniciar_tramo(self, origen, destino, tiempo_inicio, duracion, id_arista=None):
        """Compromete el convoy con un corredor completo."""
        if self._tramo is not None:
            raise ValueError("El convoy ya está recorriendo un corredor")
        if not isinstance(origen, str) or not isinstance(destino, str):
            raise ValueError("El origen y el destino deben ser texto")
        if origen != self.posicion:
            raise ValueError("El tramo debe empezar en la posición actual del convoy")
        if origen == destino:
            raise ValueError("El origen y el destino deben ser distintos")
        if not numero_finito(tiempo_inicio) or tiempo_inicio < 0:
            raise ValueError("El tiempo de inicio debe ser finito y no negativo")
        if not positivo(duracion):
            raise ValueError("La duración debe ser positiva")

        self._tramo = {
            "origen": origen,
            "destino": destino,
            "id_arista": id_arista,
            "tiempo_inicio": float(tiempo_inicio),
            "duracion": float(duracion),
        }

    def terminar_tramo(self):
        """Termina el corredor actual y deja al convoy en el destino."""
        if self._tramo is None:
            raise ValueError("El convoy no está recorriendo ningún corredor")

        origen = self._tramo["origen"]
        destino = self._tramo["destino"]
        self.anterior = origen
        self.posicion = destino
        self._tramo = None
        return destino

    def posicion_en(self, tiempo, grafo):
        """
        Devuelve la posición del convoy en ``tiempo``.

        Incluye coordenadas, progreso y datos del corredor. Todas las
        máquinas vivas usan este mismo resultado.
        """
        if not numero_finito(tiempo):
            raise ValueError("El tiempo debe ser finito")

        if self._tramo is None:
            if self.posicion not in grafo.posiciones:
                raise ValueError("La posición del convoy no existe en el grafo")
            datos = grafo.posiciones[self.posicion]
            return {
                "vertice": self.posicion,
                "origen": None,
                "destino": None,
                "id_arista": None,
                "progreso": None,
                "x": datos["x"],
                "y": datos["y"],
                "en_tramo": False,
            }

        origen = self._tramo["origen"]
        destino = self._tramo["destino"]
        if origen not in grafo.posiciones or destino not in grafo.posiciones:
            raise ValueError("El corredor actual no existe en el grafo")

        inicio = grafo.posiciones[origen]
        final = grafo.posiciones[destino]
        tiempo_inicio = self._tramo["tiempo_inicio"]
        duracion = self._tramo["duracion"]

        if tiempo <= tiempo_inicio:
            progreso = 0.0
        elif tiempo >= tiempo_inicio + duracion:
            progreso = 1.0
        else:
            progreso = (tiempo - tiempo_inicio) / duracion

        return {
            "vertice": self.posicion,
            "origen": origen,
            "destino": destino,
            "id_arista": self._tramo["id_arista"],
            "progreso": progreso,
            "x": inicio["x"] + (final["x"] - inicio["x"]) * progreso,
            "y": inicio["y"] + (final["y"] - inicio["y"]) * progreso,
            "en_tramo": True,
        }

    def estado(self):
        return {
            "posicion": self.posicion,
            "anterior": self.anterior,
            "en_tramo": self.en_tramo,
            "tramo": self.tramo,
            "maquinas_vivas": len(self.vivos()),
            "maquinas_totales": len(self.maquinas),
        }
