"""Registros históricos inmutables (§9).

Cada registro dice quién hizo qué, cuándo y sobre qué recursos, con los
motivos y resultados propios de la operación. Los agregados (Aviso, Emergencia,
Unidad) solo exponen su historial como tupla: no existe forma de editar ni
borrar un registro.
"""

from datetime import datetime

from dominio.catalogos import Catalogo
from dominio.errores import RegistroInvalido
from dominio.valores import hay_texto


class Operacion(Catalogo):
    # avisos
    AVISO_REGISTRADO = "aviso_registrado"
    NOTA_AGREGADA = "nota_agregada"
    AVISO_DESCARTADO = "aviso_descartado"
    AVISO_ACEPTADO = "aviso_aceptado"
    # emergencias
    EMERGENCIA_CREADA = "emergencia_creada"
    EMERGENCIA_CERRADA = "emergencia_cerrada"
    # misiones
    MISION_CREADA = "mision_creada"
    MISION_ASIGNADA = "mision_asignada"
    MISION_REASIGNADA = "mision_reasignada"
    MISION_RECHAZADA = "mision_rechazada"
    MISION_INICIADA = "mision_iniciada"
    MISION_NOVEDAD = "mision_novedad"
    MISION_CANCELADA = "mision_cancelada"
    MISION_FINALIZADA = "mision_finalizada"
    # recursos
    UNIDAD_REGISTRADA = "unidad_registrada"
    PERSONAL_INCORPORADO = "personal_incorporado"
    PERSONAL_RETIRADO = "personal_retirado"
    VEHICULO_CAMBIADO = "vehiculo_cambiado"
    VEHICULO_CONDICION_CAMBIADA = "vehiculo_condicion_cambiada"
    EQUIPO_INCORPORADO = "equipo_incorporado"
    EQUIPO_RETIRADO = "equipo_retirado"
    EQUIPO_CONDICION_CAMBIADA = "equipo_condicion_cambiada"
    UNIDAD_CONDICION_CAMBIADA = "unidad_condicion_cambiada"


class Registro:
    """Un registro del historial. Se valida al crearse y después no cambia.

    - recursos: los identificadores afectados (el aviso, la misión, la unidad...).
    - detalle: datos propios de la operación, como {"justificacion": "..."}.
      Todos los valores se guardan como texto.
    """

    def __init__(self, actor_id: str, fecha_hora: datetime, operacion: Operacion,
                 recursos: list[str] | tuple[str, ...], detalle: dict | None = None) -> None:
        if not hay_texto(actor_id):
            raise RegistroInvalido("El registro necesita un actor")
        if fecha_hora is None:
            raise RegistroInvalido("El registro necesita fecha y hora")
        if not Operacion.contiene(operacion):
            raise RegistroInvalido(f"Operación desconocida: {operacion!r}")
        if len(recursos) == 0:
            raise RegistroInvalido("El registro necesita los recursos afectados")
        detalle_en_texto = {}
        if detalle is not None:
            for clave in detalle:
                detalle_en_texto[clave] = str(detalle[clave])
        self._actor_id = actor_id
        self._fecha_hora = fecha_hora
        self._operacion = operacion
        self._recursos = tuple(recursos)
        self._detalle = detalle_en_texto

    @property
    def actor_id(self) -> str:
        return self._actor_id

    @property
    def fecha_hora(self) -> datetime:
        return self._fecha_hora

    @property
    def operacion(self) -> Operacion:
        return self._operacion

    @property
    def recursos(self) -> tuple[str, ...]:
        return self._recursos

    @property
    def detalle(self) -> dict[str, str]:
        """Copia del detalle: modificarla no cambia el registro."""
        return dict(self._detalle)

    def dato(self, clave: str) -> str | None:
        """Valor del detalle para una clave (p. ej. 'unidad_anterior'); None si no está."""
        return self._detalle.get(clave)
