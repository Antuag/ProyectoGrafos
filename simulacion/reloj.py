from modelo.numeros import numero_finito


class Reloj:
    """
    Reloj lógico de la partida.

    El tiempo se maneja en segundos y solo puede avanzar. Cualquier
    intento de retroceder se rechaza para no romper el orden de los
    eventos.
    """

    def __init__(self, tiempo_inicial=0.0):
        if not numero_finito(tiempo_inicial) or tiempo_inicial < 0:
            raise ValueError("El tiempo inicial debe ser un número finito no negativo")
        self._tiempo = float(tiempo_inicial)

    @property
    def tiempo(self):
        return self._tiempo

    def avanzar_a(self, nuevo_tiempo):
        """Avanza el reloj hasta ``nuevo_tiempo`` y lo devuelve."""
        if not numero_finito(nuevo_tiempo):
            raise ValueError("El nuevo tiempo debe ser un número finito")
        if nuevo_tiempo < self._tiempo:
            raise ValueError("El reloj no puede retroceder")
        self._tiempo = float(nuevo_tiempo)
        return self._tiempo
