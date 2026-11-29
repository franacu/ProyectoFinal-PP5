"""Emergencia (§7.2, §4, §8).

Es la raíz de agregado de sus misiones: toda operación sobre una misión pasa por
la emergencia, que (1) exige estar abierta, (2) delega en la misión, y (3) recién
cuando la misión aceptó la operación deja el registro histórico. Una operación
rechazada no deja cambios ni registros (PV18).

Las misiones salen de la emergencia como VistaMision (foto de solo lectura): nadie
puede saltearse la emergencia llamando a mision.cancelar() desde afuera.
"""

from __future__ import annotations  # permite nombrar una clase antes de definirla (p. ej. "-> _Estado")

import uuid
from abc import ABC, abstractmethod
from datetime import datetime
from enum import Enum

from dominio.catalogos import Gravedad, ResultadoMision, TipoSituacion
from dominio.errores import (
    AceptacionInvalida,
    EmergenciaCerrada,
    NoEncontrado,
    SinMisionExitosa,
)
from dominio.historial import Operacion, Registro
from dominio.mision import Mision, VistaMision
from dominio.unidad import Unidad
from dominio.valores import Ubicacion, hay_texto


class EstadoEmergencia(Enum):
    ABIERTA = "abierta"
    CERRADA = "cerrada"


class _Estado(ABC):
    """Privada. Cada estado decide si la emergencia admite cambios y si puede cerrarse."""

    nombre: EstadoEmergencia

    @abstractmethod
    def permitir_modificaciones(self) -> None:
        """No hace nada si está abierta; si no, lanza EmergenciaCerrada."""

    @abstractmethod
    def cerrar(self, misiones: list[Mision]) -> _Estado:
        """Devuelve el estado siguiente o lanza el motivo por el que no puede cerrarse."""


class _Abierta(_Estado):
    nombre = EstadoEmergencia.ABIERTA

    def permitir_modificaciones(self) -> None:
        pass

    def cerrar(self, misiones: list[Mision]) -> _Estado:
        # 1. Ninguna misión puede seguir pendiente, asignada o en ejecución.
        for mision in misiones:
            mision.verificar_concluida()
        # 2. Al menos una tiene que haber terminado bien (sin misiones, tampoco se cierra).
        hay_una_exitosa = False
        for mision in misiones:
            if mision.es_exitosa():
                hay_una_exitosa = True
        if not hay_una_exitosa:
            raise SinMisionExitosa("Se necesita al menos una misión finalizada con resultado satisfactorio")
        return _Cerrada()


class _Cerrada(_Estado):
    nombre = EstadoEmergencia.CERRADA

    def permitir_modificaciones(self) -> None:
        raise EmergenciaCerrada("Una emergencia cerrada no admite misiones ni modificaciones operativas")

    def cerrar(self, misiones: list[Mision]) -> _Estado:
        raise EmergenciaCerrada("La emergencia ya está cerrada")


# Privado: qué clase de estado corresponde a cada nombre guardado (factory simple).
_CLASE_DE_ESTADO = {
    EstadoEmergencia.ABIERTA: _Abierta,
    EstadoEmergencia.CERRADA: _Cerrada,
}


class Emergencia:
    def __init__(
        self,
        aviso_id: str,
        reportante_id: str,
        ubicacion: Ubicacion,
        tipo: TipoSituacion,
        gravedad: Gravedad,
        creada_en: datetime,
        operador_id: str,
        emergencia_id: str | None = None,
    ) -> None:
        if not hay_texto(aviso_id) or not hay_texto(reportante_id) or ubicacion is None:
            raise AceptacionInvalida("La emergencia necesita aviso de origen, reportante y ubicación")
        if not TipoSituacion.contiene(tipo) or not Gravedad.contiene(gravedad):
            raise AceptacionInvalida("Tipo de situación o gravedad fuera de catálogo")
        if not hay_texto(operador_id) or creada_en is None:
            raise AceptacionInvalida("La emergencia necesita operador y fecha de aceptación")
        if emergencia_id is None:
            emergencia_id = str(uuid.uuid4())  # identificador al azar que no se repite (como en la cátedra)
        self._id = emergencia_id
        self._aviso_id = aviso_id
        self._reportante_id = reportante_id
        self._ubicacion = ubicacion
        self._tipo = tipo
        self._gravedad = gravedad
        self._creada_en = creada_en
        self._estado: _Estado = _Abierta()
        self._misiones: dict[str, Mision] = {}   # clave: id de la misión
        primer_registro = Registro(
            operador_id, creada_en, Operacion.EMERGENCIA_CREADA,
            recursos=[self._id, aviso_id],
            detalle={"tipo": tipo.value, "gravedad": gravedad.name.lower()},
        )
        self._registros: list[Registro] = [primer_registro]

    @classmethod
    def restaurar(
        cls,
        *,
        emergencia_id: str,
        aviso_id: str,
        reportante_id: str,
        ubicacion: Ubicacion,
        tipo: TipoSituacion,
        gravedad: Gravedad,
        creada_en: datetime,
        estado: EstadoEmergencia,
        registros: tuple[Registro, ...],
        misiones: tuple[Mision, ...] = (),
    ) -> Emergencia:
        """Reconstruye una emergencia guardada. Recibe solo objetos del dominio.

        Cómo se lee la base (versión del documento, nombres de campos) lo resuelve
        el esquema de persistencia, no este método. Las misiones llegan ya restauradas.
        """
        if estado not in _CLASE_DE_ESTADO:
            raise AceptacionInvalida(f"Estado desconocido: {estado!r}")
        if len(registros) == 0:
            raise AceptacionInvalida("Una emergencia guardada siempre tiene su registro de creación")
        operador_id = registros[0].actor_id  # quien la creó al aceptar el aviso
        emergencia = cls(aviso_id, reportante_id, ubicacion, tipo, gravedad, creada_en,
                         operador_id, emergencia_id)
        emergencia._estado = _CLASE_DE_ESTADO[estado]()
        emergencia._registros = list(registros)
        for mision in misiones:
            emergencia._misiones[mision.id] = mision
        return emergencia

    # ── Misiones: operador (§2.2) ──────────────────────────────

    def crear_mision(self, mision: Mision, operador_id: str, fecha_hora: datetime) -> None:
        self._estado.permitir_modificaciones()        # 1. emergencia abierta
        mision.verificar_situacion(self._tipo)        # 2. la misión sirve para esta situación (§6.4)
        registro = Registro(operador_id, fecha_hora, Operacion.MISION_CREADA,
                            recursos=[self._id, mision.id], detalle={"tipo": mision.tipo.value})
        self._misiones[mision.id] = mision
        self._registros.append(registro)

    def asignar_mision(self, mision_id: str, unidad: Unidad, operador_id: str, fecha_hora: datetime) -> None:
        self._estado.permitir_modificaciones()        # 1. emergencia abierta
        mision = self._buscar_mision(mision_id)
        registro = Registro(operador_id, fecha_hora, Operacion.MISION_ASIGNADA,
                            recursos=[self._id, mision_id, unidad.id])
        mision.asignar(unidad)                        # 2–7. estado, unidad, vehículo, personal, equipo
        self._registros.append(registro)

    def reasignar_mision(self, mision_id: str, unidad_nueva: Unidad, operador_id: str,
                         fecha_hora: datetime) -> None:
        self._estado.permitir_modificaciones()
        mision = self._buscar_mision(mision_id)
        unidad_anterior_id = mision.unidad_id
        registro = Registro(operador_id, fecha_hora, Operacion.MISION_REASIGNADA,
                            recursos=[self._id, mision_id],
                            detalle={"unidad_anterior": unidad_anterior_id, "unidad_nueva": unidad_nueva.id})
        mision.reasignar(unidad_nueva)
        self._registros.append(registro)

    def cancelar_mision(self, mision_id: str, operador_id: str, fecha_hora: datetime) -> None:
        self._estado.permitir_modificaciones()
        mision = self._buscar_mision(mision_id)
        registro = Registro(operador_id, fecha_hora, Operacion.MISION_CANCELADA,
                            recursos=[self._id, mision_id],
                            detalle={"unidad_liberada": mision.unidad_id})
        mision.cancelar()
        self._registros.append(registro)

    # ── Misiones: jefe de unidad (§2.3) ────────────────────────

    def rechazar_mision(self, mision_id: str, jefe_id: str, justificacion: str, fecha_hora: datetime) -> None:
        self._estado.permitir_modificaciones()
        mision = self._buscar_mision(mision_id)
        registro = Registro(jefe_id, fecha_hora, Operacion.MISION_RECHAZADA,
                            recursos=[self._id, mision_id, str(mision.unidad_id)],
                            detalle={"justificacion": justificacion})
        mision.rechazar(jefe_id, justificacion)
        self._registros.append(registro)

    def iniciar_mision(self, mision_id: str, jefe_id: str, fecha_hora: datetime) -> None:
        self._estado.permitir_modificaciones()
        mision = self._buscar_mision(mision_id)
        registro = Registro(jefe_id, fecha_hora, Operacion.MISION_INICIADA,
                            recursos=[self._id, mision_id, str(mision.unidad_id)])
        mision.iniciar(jefe_id)
        self._registros.append(registro)

    def registrar_novedad(self, mision_id: str, jefe_id: str, texto: str, fecha_hora: datetime) -> None:
        self._estado.permitir_modificaciones()
        mision = self._buscar_mision(mision_id)
        registro = Registro(jefe_id, fecha_hora, Operacion.MISION_NOVEDAD,
                            recursos=[self._id, mision_id], detalle={"novedad": texto})
        mision.registrar_novedad(jefe_id, texto, fecha_hora)
        self._registros.append(registro)

    def finalizar_mision(self, mision_id: str, jefe_id: str, resultado: ResultadoMision, tareas: str,
                         fecha_hora: datetime) -> None:
        self._estado.permitir_modificaciones()
        mision = self._buscar_mision(mision_id)
        unidad_id = mision.unidad_id
        mision.finalizar(jefe_id, resultado, tareas, fecha_hora)  # valida el resultado antes de registrar
        registro = Registro(jefe_id, fecha_hora, Operacion.MISION_FINALIZADA,
                            recursos=[self._id, mision_id, str(unidad_id)],
                            detalle={"resultado": resultado.value, "tareas": tareas})
        self._registros.append(registro)

    # ── Cierre: supervisor (§7.2) ──────────────────────────────

    def cerrar(self, supervisor_id: str, fecha_hora: datetime) -> None:
        estado_siguiente = self._estado.cerrar(list(self._misiones.values()))
        registro = Registro(supervisor_id, fecha_hora, Operacion.EMERGENCIA_CERRADA, recursos=[self._id])
        self._estado = estado_siguiente
        self._registros.append(registro)

    # ── Lectura ────────────────────────────────────────────────

    @property
    def id(self) -> str:
        return self._id

    @property
    def aviso_id(self) -> str:
        return self._aviso_id

    @property
    def reportante_id(self) -> str:
        return self._reportante_id

    @property
    def ubicacion(self) -> Ubicacion:
        return self._ubicacion

    @property
    def tipo(self) -> TipoSituacion:
        return self._tipo

    @property
    def gravedad(self) -> Gravedad:
        """Gravedad CONFIRMADA por el operador al aceptar el aviso."""
        return self._gravedad

    @property
    def creada_en(self) -> datetime:
        """Momento de aceptación del aviso (desempata la prioridad, §4)."""
        return self._creada_en

    @property
    def estado(self) -> EstadoEmergencia:
        return self._estado.nombre

    @property
    def misiones(self) -> tuple[VistaMision, ...]:
        """Fotos de solo lectura de las misiones (no las misiones mismas)."""
        vistas = []
        for mision in self._misiones.values():
            vistas.append(mision.vista())
        return tuple(vistas)

    @property
    def registros(self) -> tuple[Registro, ...]:
        return tuple(self._registros)

    @property
    def clave_de_prioridad(self) -> tuple[int, datetime]:
        """Menor clave = más urgente: gravedad Alta primero y, a igual gravedad, la más antigua."""
        return (-self._gravedad.value, self._creada_en)

    def _buscar_mision(self, mision_id: str) -> Mision:
        """Privado."""
        if mision_id not in self._misiones:
            raise NoEncontrado(f"La emergencia no tiene la misión {mision_id}")
        return self._misiones[mision_id]


def abiertas_por_prioridad(emergencias) -> tuple[Emergencia, ...]:
    """Emergencias abiertas ordenadas Alta, Media, Baja y, dentro de cada nivel, por aceptación (PV03)."""
    abiertas = []
    for emergencia in emergencias:
        if emergencia.estado is EstadoEmergencia.ABIERTA:
            abiertas.append(emergencia)
    return tuple(sorted(abiertas, key=_prioridad_de))


def _prioridad_de(emergencia: Emergencia) -> tuple[int, datetime]:
    """Privada: criterio de orden que usa sorted()."""
    return emergencia.clave_de_prioridad
