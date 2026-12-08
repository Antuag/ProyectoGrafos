class MediosTraslado:
    """Recuerda el último transporte de cada soldado a partir del registro."""

    def __init__(self):
        self._leidos = 0
        self._por_soldado = {}

    def actualizar(self, eventos):
        for evento in eventos[self._leidos :]:
            if evento["tipo"] == "TRASLADO":
                datos = evento["datos"]
                for soldado in datos["soldados"]:
                    self._por_soldado[soldado] = datos["medio"]
        self._leidos = len(eventos)

    def soldado_en_base(self, soldados):
        # El marcador de Base aparece cuando vuelve alguien por sus propios medios o en vuelo.
        return next(
            (s["id"] for s in soldados if self._por_soldado.get(s["id"]) in ("pie", "helicoptero")),
            None,
        )

    def soldado_en_torre(self, ids):
        return next((soldado for soldado in ids if self._por_soldado.get(soldado) != "moto"), None)
