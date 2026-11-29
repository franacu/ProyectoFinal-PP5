"""Aviso y sus objetos valor (§2.1, §7.1).

Decisiones:
- Aviso es una ENTIDAD: tiene identidad y cambia de estado.
- Nota y Descarte son OBJETOS VALOR: se validan al crearse y después no cambian
  (solo tienen propiedades de lectura).
- El comportamiento que depende del estado vive en el estado (patrón State):
  el aviso le delega y no pregunta "¿estás pendiente?".
- Las fechas entran como parámetro: el dominio nunca llama a datetime.now().
- Cada operación valida TODO antes de modificar algo (R6).
"""

from __future__ import annotations  # permite nombrar una clase antes de definirla (p. ej. "-> _Estado")

import uuid
from abc import ABC, abstractmethod
from datetime import datetime
from enum import Enum

from dominio.catalogos import Gravedad, TipoSituacion
from dominio.emergencia import Emergencia
from dominio.errores import (
    AvisoNoPendiente,
    DatoDeAvisoInvalido,
    DescarteInvalido,
    JustificacionVacia,
    NotaDeOtroAutor,
    NotaInvalida,
)
from dominio.historial import Operacion, Registro
from dominio.valores import Ubicacion, hay_texto  # Ubicacion se sigue exportando desde acá


# ── Objetos valor ─────────────────────────────────────────────

class Nota:
    """Información adicional que agrega el reportante mientras el aviso está pendiente (R2)."""

    def __init__(self, autor_id: str, texto: str, fecha_hora: datetime) -> None:
        if not hay_texto(autor_id):
            raise NotaInvalida("La nota necesita un autor")
        if not hay_texto(texto):
            raise NotaInvalida("La nota no puede estar vacía")
        if fecha_hora is None:
            raise NotaInvalida("La nota necesita fecha y hora")
        self._autor_id = autor_id
        self._texto = texto
        self._fecha_hora = fecha_hora

    @property
    def autor_id(self) -> str:
        return self._autor_id

    @property
    def texto(self) -> str:
        return self._texto

    @property
    def fecha_hora(self) -> datetime:
        return self._fecha_hora


class Descarte:
    """Quién descartó el aviso, por qué y cuándo (R4)."""

    def __init__(self, operador_id: str, justificacion: str, fecha_hora: datetime) -> None:
        if not hay_texto(justificacion):
            raise JustificacionVacia("Descartar exige una justificación")
        if not hay_texto(operador_id):
            raise DescarteInvalido("El descarte necesita un operador")
        if fecha_hora is None:
            raise DescarteInvalido("El descarte necesita fecha y hora")
        self._operador_id = operador_id
        self._justificacion = justificacion
        self._fecha_hora = fecha_hora

    @property
    def operador_id(self) -> str:
        return self._operador_id

    @property
    def justificacion(self) -> str:
        return self._justificacion

    @property
    def fecha_hora(self) -> datetime:
        return self._fecha_hora


# ── Estados del aviso (State) ─────────────────────────────────

class EstadoAviso(Enum):
    """Nombre público del estado (lo usan la API y la base de datos)."""

    PENDIENTE = "pendiente"
    ACEPTADO = "aceptado"
    DESCARTADO = "descartado"


class _Estado(ABC):
    """Privada. Cada estado decide qué operaciones admite. El Aviso solo le delega."""

    nombre: EstadoAviso

    @abstractmethod
    def permitir_nota(self) -> None:
        """No hace nada si admite notas; si no, lanza AvisoNoPendiente."""

    @abstractmethod
    def descartar(self) -> _Estado:
        """Devuelve el estado siguiente, o lanza AvisoNoPendiente."""

    @abstractmethod
    def aceptar(self) -> _Estado:
        """Devuelve el estado siguiente, o lanza AvisoNoPendiente."""

    @abstractmethod
    def validar_descarte(self, descarte: Descarte | None) -> None:
        """Al reconstruir un aviso guardado: ¿el descarte es coherente con el estado?"""


class _Pendiente(_Estado):
    nombre = EstadoAviso.PENDIENTE

    def permitir_nota(self) -> None:
        pass

    def descartar(self) -> _Estado:
        return _Descartado()

    def aceptar(self) -> _Estado:
        return _Aceptado()

    def validar_descarte(self, descarte: Descarte | None) -> None:
        if descarte is not None:
            raise DatoDeAvisoInvalido("Un aviso pendiente no tiene descarte")


class _Aceptado(_Estado):
    nombre = EstadoAviso.ACEPTADO

    def permitir_nota(self) -> None:
        raise AvisoNoPendiente("Un aviso aceptado no puede agregar notas")

    def descartar(self) -> _Estado:
        raise AvisoNoPendiente("Un aviso aceptado no puede evaluarse")

    def aceptar(self) -> _Estado:
        raise AvisoNoPendiente("Un aviso aceptado ya originó su emergencia")

    def validar_descarte(self, descarte: Descarte | None) -> None:
        if descarte is not None:
            raise DatoDeAvisoInvalido("Un aviso aceptado no tiene descarte")


class _Descartado(_Estado):
    nombre = EstadoAviso.DESCARTADO

    def permitir_nota(self) -> None:
        raise AvisoNoPendiente("Un aviso descartado no puede agregar notas")

    def descartar(self) -> _Estado:
        raise AvisoNoPendiente("Un aviso descartado no puede evaluarse")

    def aceptar(self) -> _Estado:
        raise AvisoNoPendiente("Un aviso descartado no puede aceptarse")

    def validar_descarte(self, descarte: Descarte | None) -> None:
        if descarte is None:
            raise DatoDeAvisoInvalido("Un aviso descartado conserva su descarte")


# Privado: qué clase de estado corresponde a cada nombre guardado (factory simple).
_CLASE_DE_ESTADO = {
    EstadoAviso.PENDIENTE: _Pendiente,
    EstadoAviso.ACEPTADO: _Aceptado,
    EstadoAviso.DESCARTADO: _Descartado,
}


# ── Entidad ───────────────────────────────────────────────────

class Aviso:
    def __init__(
        self,
        reportante_id: str,
        ubicacion: Ubicacion,
        tipo: TipoSituacion,
        gravedad_estimada: Gravedad,
        descripcion: str,
        registrado_en: datetime,
        aviso_id: str | None = None,
    ) -> None:
        _validar_datos(reportante_id, ubicacion, tipo, gravedad_estimada, descripcion, registrado_en)
        if aviso_id is None:
            aviso_id = str(uuid.uuid4())  # identificador al azar que no se repite (como en la cátedra)
        self._id = aviso_id
        self._reportante_id = reportante_id
        self._ubicacion = ubicacion
        self._tipo = tipo
        self._gravedad_estimada = gravedad_estimada
        self._descripcion = descripcion.strip()
        self._registrado_en = registrado_en
        self._estado: _Estado = _Pendiente()  # R1: todo aviso nace pendiente
        self._notas: list[Nota] = []
        self._descarte: Descarte | None = None
        primer_registro = Registro(
            reportante_id, registrado_en, Operacion.AVISO_REGISTRADO,
            recursos=[self._id],
            detalle={"tipo": tipo.value, "gravedad": gravedad_estimada.name.lower()},
        )
        self._registros: list[Registro] = [primer_registro]

    @classmethod
    def restaurar(
        cls,
        *,
        aviso_id: str,
        reportante_id: str,
        ubicacion: Ubicacion,
        tipo: TipoSituacion,
        gravedad_estimada: Gravedad,
        descripcion: str,
        registrado_en: datetime,
        estado: EstadoAviso,
        notas: tuple[Nota, ...] = (),
        descarte: Descarte | None = None,
        registros: tuple[Registro, ...] = (),
    ) -> Aviso:
        """Reconstruye un aviso guardado. Recibe solo objetos del dominio.

        La lectura de la base (versión del documento, nombres de campos) la resuelve
        el esquema de persistencia (app/avisos/esquema_mongo.py), no este método.
        """
        if estado not in _CLASE_DE_ESTADO:
            raise DatoDeAvisoInvalido(f"Estado desconocido: {estado!r}")
        estado_guardado = _CLASE_DE_ESTADO[estado]()
        estado_guardado.validar_descarte(descarte)
        aviso = cls(reportante_id, ubicacion, tipo, gravedad_estimada, descripcion, registrado_en, aviso_id)
        aviso._estado = estado_guardado
        aviso._notas = list(notas)
        aviso._descarte = descarte
        if len(registros) > 0:
            aviso._registros = list(registros)
        return aviso

    # ── Comportamiento ─────────────────────────────────────────

    def agregar_nota(self, autor_id: str, texto: str, fecha_hora: datetime) -> Nota:
        """R2, R3, R5, R6 y §2.1 (solo el reportante)."""
        self._estado.permitir_nota()                 # lanza si ya no está pendiente
        if autor_id != self._reportante_id:
            raise NotaDeOtroAutor("Solo el reportante del aviso puede agregarle notas")
        nota = Nota(autor_id, texto, fecha_hora)     # valida antes de tocar la lista
        registro = Registro(autor_id, fecha_hora, Operacion.NOTA_AGREGADA, recursos=[self._id])
        # recién acá cambia el aviso: todo lo que podía fallar ya pasó
        self._notas.append(nota)
        self._registros.append(registro)
        return nota

    def descartar(self, operador_id: str, justificacion: str, fecha_hora: datetime) -> None:
        """R4, R5, R6."""
        estado_siguiente = self._estado.descartar()  # lanza si ya no está pendiente
        descarte = Descarte(operador_id, justificacion, fecha_hora)
        registro = Registro(operador_id, fecha_hora, Operacion.AVISO_DESCARTADO,
                            recursos=[self._id], detalle={"justificacion": descarte.justificacion})
        # recién acá cambia el aviso: todo lo que podía fallar ya pasó
        self._descarte = descarte
        self._estado = estado_siguiente
        self._registros.append(registro)

    def aceptar(self, operador_id: str, tipo: TipoSituacion, gravedad: Gravedad,
                fecha_hora: datetime) -> Emergencia:
        """§2.2, §7.1: acepta el aviso, confirma o corrige tipo y gravedad y origina UNA emergencia.

        Los datos originales del aviso no se pisan: la emergencia guarda los confirmados.
        """
        estado_siguiente = self._estado.aceptar()    # lanza si ya no está pendiente
        emergencia = Emergencia(self._id, self._reportante_id, self._ubicacion, tipo, gravedad,
                                fecha_hora, operador_id)  # valida todo antes de que cambie el aviso
        registro = Registro(operador_id, fecha_hora, Operacion.AVISO_ACEPTADO,
                            recursos=[self._id, emergencia.id],
                            detalle={"tipo": tipo.value, "gravedad": gravedad.name.lower()})
        # recién acá cambia el aviso: todo lo que podía fallar ya pasó
        self._estado = estado_siguiente
        self._registros.append(registro)
        return emergencia

    # ── Lectura (sin setters: nadie cambia el aviso desde afuera) ─

    @property
    def id(self) -> str:
        return self._id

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
    def gravedad_estimada(self) -> Gravedad:
        return self._gravedad_estimada

    @property
    def descripcion(self) -> str:
        return self._descripcion

    @property
    def registrado_en(self) -> datetime:
        return self._registrado_en

    @property
    def estado(self) -> EstadoAviso:
        """Solo el nombre del estado: el objeto estado no sale del aviso."""
        return self._estado.nombre

    @property
    def notas(self) -> tuple[Nota, ...]:
        """Tupla: aviso.notas.append(...) no existe, R2 no se puede saltear."""
        return tuple(self._notas)

    @property
    def descarte(self) -> Descarte | None:
        return self._descarte

    @property
    def registros(self) -> tuple[Registro, ...]:
        """Historial inmutable del aviso (§9)."""
        return tuple(self._registros)


def _validar_datos(reportante_id, ubicacion, tipo, gravedad, descripcion, registrado_en) -> None:
    """Privada: valida los datos de un aviso nuevo antes de crearlo (R1)."""
    if not hay_texto(reportante_id):
        raise DatoDeAvisoInvalido("El aviso necesita un reportante")
    if ubicacion is None:
        raise DatoDeAvisoInvalido("El aviso necesita una ubicación")
    if not TipoSituacion.contiene(tipo):
        raise DatoDeAvisoInvalido(f"Tipo de situación fuera de catálogo: {tipo!r}")
    if not Gravedad.contiene(gravedad):
        raise DatoDeAvisoInvalido(f"Gravedad fuera de catálogo: {gravedad!r}")
    if not hay_texto(descripcion):
        raise DatoDeAvisoInvalido("El aviso necesita una descripción")
    if registrado_en is None:
        raise DatoDeAvisoInvalido("El aviso necesita fecha y hora de registro")
