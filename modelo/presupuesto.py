from typing import NamedTuple, Optional

from modelo.numeros import numero_finito, no_negativo, positivo


class Movimiento(NamedTuple):
    """Registro de una operación de dinero."""

    tiempo: float
    tipo: str
    monto: float
    disponible: float
    reservado: float
    motivo: str
    referencia: Optional[str]


class Reserva(NamedTuple):
    """Dinero comprometido que todavía no se ha gastado."""

    id_reserva: str
    monto: float
    motivo: str
    referencia: Optional[str]


class Presupuesto:
    """
    Presupuesto de la partida.

    Separa el dinero disponible del reservado. Una reserva descuenta del
    disponible, pero solo se convierte en gasto al confirmarse. Nunca se
    permite que el saldo quede negativo.
    """

    def __init__(self, inicial=0.0):
        if not no_negativo(inicial):
            raise ValueError("El presupuesto inicial debe ser finito y no negativo")
        self._disponible = float(inicial)
        self._reservado = 0.0
        self._gastado = 0.0
        self._reservas = {}
        self._historial = []
        self._siguiente_reserva = 1

    @property
    def disponible(self):
        return self._disponible

    @property
    def reservado(self):
        return self._reservado

    @property
    def gastado(self):
        return self._gastado

    @property
    def total(self):
        return self._disponible + self._reservado

    @property
    def historial(self):
        return list(self._historial)

    def reservas_activas(self):
        return dict(self._reservas)

    def _validar_tiempo(self, tiempo):
        if tiempo is None:
            return 0.0
        if not numero_finito(tiempo) or tiempo < 0:
            raise ValueError("El tiempo debe ser finito y no negativo")
        return float(tiempo)

    def _registrar(self, tiempo, tipo, monto, motivo, referencia):
        self._historial.append(
            Movimiento(
                tiempo=tiempo,
                tipo=tipo,
                monto=monto,
                disponible=self._disponible,
                reservado=self._reservado,
                motivo=motivo,
                referencia=referencia,
            )
        )

    def reservar(self, monto, motivo, referencia=None, tiempo=None):
        """
        Compromete ``monto`` del disponible.

        Devuelve el ID de la reserva, o ``None`` si no hay saldo.
        """
        if not positivo(monto):
            raise ValueError("El monto a reservar debe ser positivo")
        if not isinstance(motivo, str) or not motivo.strip():
            raise ValueError("La reserva necesita un motivo")
        tiempo = self._validar_tiempo(tiempo)

        if monto > self._disponible + 1e-9:
            self._registrar(
                tiempo,
                "reserva_rechazada",
                float(monto),
                motivo,
                referencia,
            )
            return None

        id_reserva = f"R{self._siguiente_reserva}"
        self._siguiente_reserva += 1

        self._disponible -= float(monto)
        self._reservado += float(monto)
        self._reservas[id_reserva] = Reserva(
            id_reserva=id_reserva,
            monto=float(monto),
            motivo=motivo,
            referencia=referencia,
        )
        self._registrar(tiempo, "reserva", float(monto), motivo, referencia)
        return id_reserva

    def confirmar(self, id_reserva, tiempo=None):
        """Convierte una reserva en gasto. Devuelve True si existía."""
        reserva = self._reservas.pop(id_reserva, None)
        if reserva is None:
            return False

        tiempo = self._validar_tiempo(tiempo)
        self._reservado -= reserva.monto
        if self._reservado < 1e-9:
            self._reservado = 0.0
        self._gastado += reserva.monto
        self._registrar(
            tiempo,
            "confirmacion",
            reserva.monto,
            reserva.motivo,
            reserva.referencia,
        )
        return True

    def liberar(self, id_reserva, tiempo=None):
        """Devuelve una reserva al disponible. Devuelve True si existía."""
        reserva = self._reservas.pop(id_reserva, None)
        if reserva is None:
            return False

        tiempo = self._validar_tiempo(tiempo)
        self._reservado -= reserva.monto
        if self._reservado < 1e-9:
            self._reservado = 0.0
        self._disponible += reserva.monto
        self._registrar(
            tiempo,
            "liberacion",
            reserva.monto,
            reserva.motivo,
            reserva.referencia,
        )
        return True

    def ingresar(self, monto, motivo, tiempo=None, referencia=None):
        """Registra una recompensa u otro ingreso."""
        if not positivo(monto):
            raise ValueError("El monto a ingresar debe ser positivo")
        if not isinstance(motivo, str) or not motivo.strip():
            raise ValueError("El ingreso necesita un motivo")
        tiempo = self._validar_tiempo(tiempo)

        self._disponible += float(monto)
        self._registrar(tiempo, "ingreso", float(monto), motivo, referencia)

    def estado(self):
        """Datos del presupuesto listos para la interfaz."""
        return {
            "disponible": self._disponible,
            "reservado": self._reservado,
            "gastado": self._gastado,
            "total": self.total,
            "reservas": len(self._reservas),
        }
