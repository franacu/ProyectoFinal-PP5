"""Misiones (§6, §8).

Dos ejes de polimorfismo, cada uno resuelto SIN preguntar por tipo ni por estado:

1. TIPO de misión (Evacuacion, Rescate, AsistenciaSanitaria): cada clase sabe en qué
   situaciones se admite, qué puestos de personal pide, qué vehículo y qué equipo.
   La unidad le pregunta a la misión y el vehículo responde (doble despacho).
2. ESTADO de la misión (State): cada estado decide qué operaciones admite y a qué
   estado pasa. Lo que no admite se rechaza por defecto en la clase base.

La unidad asignada se guarda con Null Object (_SinUnidad / _ConUnidad): liberar la
unidad de una misión pendiente es "no hacer nada", sin un if.

Cada operación verifica TODO antes de modificar algo (§9, PV18).
"""

from __future__ import annotations  # permite nombrar una clase antes de definirla (p. ej. "-> _Estado")

import uuid
from abc import ABC, abstractmethod
from datetime import datetime
from enum import Enum

from dominio.catalogos import CategoriaEquipo, Competencia, ResultadoMision, TipoMision, TipoSituacion
from dominio.distribucion import existe_distribucion
from dominio.errores import (
    EquipamientoInsuficiente,
    JustificacionVacia,
    MisionEnEstadoInvalido,
    MisionIncompatible,
    MisionInvalida,
    MisionSinConcluir,
    NoEsJefeDeLaUnidad,
    PersonalInsuficiente,
    ResultadoInvalido,
)
from dominio.personal import Persona
from dominio.unidad import Unidad
from dominio.valores import es_entero_positivo, hay_texto
from dominio.vehiculos import Vehiculo


# ── Objetos valor ─────────────────────────────────────────────

class Novedad:
    """Lo que informa el jefe durante la ejecución (§2.3)."""

    def __init__(self, jefe_id: str, texto: str, fecha_hora: datetime) -> None:
        if not hay_texto(texto) or not hay_texto(jefe_id) or fecha_hora is None:
            raise MisionInvalida("La novedad necesita autor, texto y fecha")
        self._jefe_id = jefe_id
        self._texto = texto
        self._fecha_hora = fecha_hora

    @property
    def jefe_id(self) -> str:
        return self._jefe_id

    @property
    def texto(self) -> str:
        return self._texto

    @property
    def fecha_hora(self) -> datetime:
        return self._fecha_hora


class Resultado:
    """Lo que registra el jefe al finalizar (§2.3): resultado y tareas realizadas."""

    def __init__(self, resultado: ResultadoMision, tareas: str, fecha_hora: datetime) -> None:
        if not ResultadoMision.contiene(resultado):
            raise ResultadoInvalido("Resultado fuera de catálogo")
        if not hay_texto(tareas):
            raise ResultadoInvalido("Finalizar exige describir las tareas realizadas")
        if fecha_hora is None:
            raise ResultadoInvalido("El resultado necesita fecha y hora")
        self._resultado = resultado
        self._tareas = tareas
        self._fecha_hora = fecha_hora

    @property
    def resultado(self) -> ResultadoMision:
        return self._resultado

    @property
    def tareas(self) -> str:
        return self._tareas

    @property
    def fecha_hora(self) -> datetime:
        return self._fecha_hora

    @property
    def satisfactorio(self) -> bool:
        return self._resultado is ResultadoMision.SATISFACTORIO


class VistaMision:
    """Foto de solo lectura de una misión: es lo que sale de la emergencia.

    No tiene operaciones: para cancelar, asignar, etc. hay que pasar por la emergencia.
    """

    def __init__(self, mision_id: str, tipo: TipoMision, objetivo: str, estado: EstadoMision,
                 unidad_id: str | None, novedades: tuple[Novedad, ...], resultado: Resultado | None,
                 cantidad_personas: int | None) -> None:
        self._id = mision_id
        self._tipo = tipo
        self._objetivo = objetivo
        self._estado = estado
        self._unidad_id = unidad_id
        self._novedades = novedades
        self._resultado = resultado
        self._cantidad_personas = cantidad_personas

    @property
    def id(self) -> str:
        return self._id

    @property
    def tipo(self) -> TipoMision:
        return self._tipo

    @property
    def objetivo(self) -> str:
        return self._objetivo

    @property
    def estado(self) -> EstadoMision:
        return self._estado

    @property
    def unidad_id(self) -> str | None:
        return self._unidad_id

    @property
    def novedades(self) -> tuple[Novedad, ...]:
        return self._novedades

    @property
    def resultado(self) -> Resultado | None:
        return self._resultado

    @property
    def cantidad_personas(self) -> int | None:
        """Solo las evacuaciones la tienen; en las demás es None."""
        return self._cantidad_personas


# ── Estados (State) ───────────────────────────────────────────

class EstadoMision(Enum):
    """Nombre público del estado (§8.1)."""

    PENDIENTE = "pendiente"
    ASIGNADA = "asignada"
    EN_EJECUCION = "en_ejecucion"
    FINALIZADA = "finalizada"
    CANCELADA = "cancelada"


class _Estado(ABC):
    """Privada. Cada operación devuelve el estado siguiente.

    Por defecto, todas las operaciones se rechazan: cada estado redefine solo las que admite.
    """

    nombre: EstadoMision

    def _operacion_no_admitida(self, operacion: str) -> MisionEnEstadoInvalido:
        """Privado: arma el error con el motivo (p. ej. "Una misión pendiente no puede iniciarse")."""
        return MisionEnEstadoInvalido(f"Una misión {self.nombre.value} no puede {operacion}")

    def asignar(self) -> _Estado:
        raise self._operacion_no_admitida("asignarse")

    def reasignar(self) -> _Estado:
        raise self._operacion_no_admitida("reasignarse")

    def rechazar(self) -> _Estado:
        raise self._operacion_no_admitida("rechazarse")

    def iniciar(self) -> _Estado:
        raise self._operacion_no_admitida("iniciarse")

    def permitir_novedad(self) -> None:
        raise self._operacion_no_admitida("registrar novedades")

    def finalizar(self) -> _Estado:
        raise self._operacion_no_admitida("finalizarse")

    def cancelar(self) -> _Estado:
        raise self._operacion_no_admitida("cancelarse")

    def verificar_concluida(self) -> None:
        raise MisionSinConcluir(f"Hay una misión {self.nombre.value}: debe finalizar o cancelarse")

    def es_exitosa(self, resultado: Resultado | None) -> bool:
        return False


class _Pendiente(_Estado):
    nombre = EstadoMision.PENDIENTE

    def asignar(self) -> _Estado:
        return _Asignada()

    def cancelar(self) -> _Estado:
        return _Cancelada()


class _Asignada(_Estado):
    nombre = EstadoMision.ASIGNADA

    def reasignar(self) -> _Estado:
        return _Asignada()

    def rechazar(self) -> _Estado:
        return _Pendiente()

    def iniciar(self) -> _Estado:
        return _EnEjecucion()

    def cancelar(self) -> _Estado:
        return _Cancelada()


class _EnEjecucion(_Estado):
    nombre = EstadoMision.EN_EJECUCION

    def permitir_novedad(self) -> None:
        pass

    def finalizar(self) -> _Estado:
        return _Finalizada()


class _Finalizada(_Estado):
    nombre = EstadoMision.FINALIZADA

    def verificar_concluida(self) -> None:
        pass

    def es_exitosa(self, resultado: Resultado | None) -> bool:
        return resultado is not None and resultado.satisfactorio


class _Cancelada(_Estado):
    nombre = EstadoMision.CANCELADA

    def verificar_concluida(self) -> None:
        pass


# Privado: qué clase de estado corresponde a cada nombre guardado (factory simple).
_CLASE_DE_ESTADO = {
    EstadoMision.PENDIENTE: _Pendiente,
    EstadoMision.ASIGNADA: _Asignada,
    EstadoMision.EN_EJECUCION: _EnEjecucion,
    EstadoMision.FINALIZADA: _Finalizada,
    EstadoMision.CANCELADA: _Cancelada,
}


# ── Unidad asignada (Null Object) ─────────────────────────────

class _Asignacion(ABC):
    """Privada. La unidad de la misión: o no hay ninguna, o hay una."""

    @property
    @abstractmethod
    def unidad_id(self) -> str | None: ...

    @abstractmethod
    def liberar(self, mision_id: str) -> None: ...

    @abstractmethod
    def exigir_jefe(self, persona_id: str) -> None: ...


class _SinUnidad(_Asignacion):
    """Null Object: se comporta como una unidad, pero "no hace nada" o rechaza."""

    @property
    def unidad_id(self) -> None:
        return None

    def liberar(self, mision_id: str) -> None:
        pass  # no hay unidad que liberar

    def exigir_jefe(self, persona_id: str) -> None:
        raise NoEsJefeDeLaUnidad("La misión no tiene una unidad asignada")


class _ConUnidad(_Asignacion):
    def __init__(self, unidad: Unidad) -> None:
        self._unidad = unidad

    @property
    def unidad_id(self) -> str:
        return self._unidad.id

    def liberar(self, mision_id: str) -> None:
        self._unidad.liberar(mision_id)

    def exigir_jefe(self, persona_id: str) -> None:
        self._unidad.exigir_jefe(persona_id)


# ── Misión (abstracta) ────────────────────────────────────────

class Mision(ABC):
    tipo: TipoMision                               # cada subclase pone el suyo
    situaciones_admitidas: tuple[TipoSituacion, ...]  # §6.4
    puestos: tuple[Competencia, ...]               # §6.1–6.3: un puesto = una persona distinta

    def __init__(self, objetivo: str, mision_id: str | None = None) -> None:
        if not hay_texto(objetivo):
            raise MisionInvalida("La misión necesita un objetivo")
        if mision_id is None:
            mision_id = str(uuid.uuid4())  # identificador al azar que no se repite (como en la cátedra)
        self._id = mision_id
        self._objetivo = objetivo.strip()
        self._estado: _Estado = _Pendiente()
        self._asignacion: _Asignacion = _SinUnidad()
        self._novedades: list[Novedad] = []
        self._resultado: Resultado | None = None

    @classmethod
    def crear(cls, objetivo: str, cantidad_personas: int | None, mision_id: str | None = None) -> Mision:
        """Crea una misión de esta clase. Por defecto la cantidad de personas no se usa;
        Evacuacion redefine este método porque sí la necesita."""
        return cls(objetivo, mision_id)

    @classmethod
    def restaurar(
        cls,
        *,
        mision_id: str,
        objetivo: str,
        cantidad_personas: int | None,
        estado: EstadoMision,
        unidad: Unidad | None,
        novedades: tuple[Novedad, ...],
        resultado: Resultado | None,
    ) -> Mision:
        """Reconstruye una misión guardada. Recibe solo objetos del dominio.

        `unidad` es la unidad ya restaurada (la misma instancia que está en la flota).
        Se verifica que el estado y la unidad sean coherentes antes de devolverla.
        """
        if estado not in _CLASE_DE_ESTADO:
            raise MisionInvalida(f"Estado de misión desconocido: {estado!r}")
        # Asignada o en ejecución: la unidad tiene que estar reservada para esta misión.
        # Finalizada: conserva la unidad que la ejecutó, ya liberada (dato histórico).
        if estado is EstadoMision.ASIGNADA or estado is EstadoMision.EN_EJECUCION:
            if unidad is None or unidad.mision_comprometida_id != mision_id:
                raise MisionInvalida(f"Una misión {estado.value} necesita su unidad comprometida con ella")
        mision = cls.crear(objetivo, cantidad_personas, mision_id)
        mision._estado = _CLASE_DE_ESTADO[estado]()
        if unidad is None:
            mision._asignacion = _SinUnidad()
        else:
            mision._asignacion = _ConUnidad(unidad)
        mision._novedades = list(novedades)
        mision._resultado = resultado
        return mision

    @property
    def cantidad_personas(self) -> int | None:
        """Por defecto una misión no traslada personas (solo la evacuación lo hace)."""
        return None

    # ── Lo que cada tipo de misión define ──────────────────────

    @abstractmethod
    def verificar_vehiculo(self, vehiculo: Vehiculo) -> None:
        """Doble despacho: el vehículo decide si sirve (o lanza VehiculoIncompatible)."""

    @abstractmethod
    def verificar_equipamiento(self, unidad: Unidad) -> None:
        """Lanza EquipamientoInsuficiente si falta un elemento operativo requerido."""

    def verificar_personal(self, personal: tuple[Persona, ...]) -> None:
        if not existe_distribucion(self.puestos, personal):
            nombres_de_puestos = []
            for competencia in self.puestos:
                nombres_de_puestos.append(competencia.value)
            raise PersonalInsuficiente(
                f"No hay personas distintas que cubran: {', '.join(nombres_de_puestos)}")

    def verificar_situacion(self, situacion: TipoSituacion) -> None:
        if situacion not in self.situaciones_admitidas:
            raise MisionIncompatible(
                f"Una misión de {self.tipo.value} no está contemplada para {situacion.value}")

    def _exigir_equipo(self, unidad: Unidad, categoria: CategoriaEquipo) -> None:
        """Privado: lo usan las misiones que piden un equipo."""
        if not unidad.tiene_equipo_operativo(categoria):
            raise EquipamientoInsuficiente(f"Falta un {categoria.value} operativo")

    # ── Operaciones del operador (§2.2) ────────────────────────

    def asignar(self, unidad: Unidad) -> None:
        estado_siguiente = self._estado.asignar()   # lanza si el estado no lo admite
        unidad.comprometer(self)                    # verifica todo; si falla no cambió nada
        self._asignacion = _ConUnidad(unidad)
        self._estado = estado_siguiente

    def reasignar(self, unidad_nueva: Unidad) -> None:
        estado_siguiente = self._estado.reasignar()
        asignacion_anterior = self._asignacion
        unidad_nueva.comprometer(self)              # si falla, la anterior sigue asignada y reservada
        asignacion_anterior.liberar(self._id)
        self._asignacion = _ConUnidad(unidad_nueva)
        self._estado = estado_siguiente

    def cancelar(self) -> None:
        estado_siguiente = self._estado.cancelar()
        self._asignacion.liberar(self._id)          # sin unidad: no hace nada (Null Object)
        self._asignacion = _SinUnidad()
        self._estado = estado_siguiente

    # ── Operaciones del jefe de la unidad (§2.3) ───────────────

    def rechazar(self, jefe_id: str, justificacion: str) -> None:
        estado_siguiente = self._estado.rechazar()
        self._asignacion.exigir_jefe(jefe_id)
        if not hay_texto(justificacion):
            raise JustificacionVacia("Rechazar una misión exige una justificación")
        self._asignacion.liberar(self._id)
        self._asignacion = _SinUnidad()
        self._estado = estado_siguiente

    def iniciar(self, jefe_id: str) -> None:
        estado_siguiente = self._estado.iniciar()
        self._asignacion.exigir_jefe(jefe_id)
        self._estado = estado_siguiente

    def registrar_novedad(self, jefe_id: str, texto: str, fecha_hora: datetime) -> None:
        self._estado.permitir_novedad()
        self._asignacion.exigir_jefe(jefe_id)
        novedad = Novedad(jefe_id, texto, fecha_hora)  # valida antes de tocar la lista
        self._novedades.append(novedad)

    def finalizar(self, jefe_id: str, resultado: ResultadoMision, tareas: str, fecha_hora: datetime) -> None:
        estado_siguiente = self._estado.finalizar()
        self._asignacion.exigir_jefe(jefe_id)
        resultado_final = Resultado(resultado, tareas, fecha_hora)  # se valida antes de liberar la unidad
        self._asignacion.liberar(self._id)
        self._resultado = resultado_final
        self._estado = estado_siguiente

    # ── Para la emergencia ─────────────────────────────────────

    def verificar_concluida(self) -> None:
        self._estado.verificar_concluida()

    def es_exitosa(self) -> bool:
        return self._estado.es_exitosa(self._resultado)

    # ── Lectura ────────────────────────────────────────────────

    @property
    def id(self) -> str:
        return self._id

    @property
    def estado(self) -> EstadoMision:
        return self._estado.nombre

    @property
    def unidad_id(self) -> str | None:
        return self._asignacion.unidad_id

    def vista(self) -> VistaMision:
        return VistaMision(self._id, self.tipo, self._objetivo, self.estado, self.unidad_id,
                           tuple(self._novedades), self._resultado, self.cantidad_personas)


# ── Los tres tipos de misión ──────────────────────────────────

class Evacuacion(Mision):
    """§6.1: traslada una cantidad de personas. Sin equipamiento especializado."""

    tipo = TipoMision.EVACUACION
    situaciones_admitidas = (TipoSituacion.INUNDACION, TipoSituacion.INCENDIO)
    puestos = (Competencia.CONDUCCION, Competencia.EVACUACION)

    def __init__(self, objetivo: str, cantidad_personas: int, mision_id: str | None = None) -> None:
        if not es_entero_positivo(cantidad_personas):
            raise MisionInvalida("La cantidad de personas a evacuar debe ser un entero positivo")
        super().__init__(objetivo, mision_id)
        self._cantidad_personas = cantidad_personas

    @classmethod
    def crear(cls, objetivo: str, cantidad_personas: int | None, mision_id: str | None = None) -> Mision:
        return cls(objetivo, cantidad_personas, mision_id)

    @property
    def cantidad_personas(self) -> int:
        return self._cantidad_personas

    def verificar_vehiculo(self, vehiculo: Vehiculo) -> None:
        vehiculo.verificar_evacuacion(self._cantidad_personas)

    def verificar_equipamiento(self, unidad: Unidad) -> None:
        pass  # las evacuaciones no requieren equipamiento especializado (§5.5)


class Rescate(Mision):
    """§6.2: conductor + dos rescatistas distintos entre sí y un equipo de rescate operativo."""

    tipo = TipoMision.RESCATE
    situaciones_admitidas = (TipoSituacion.INUNDACION, TipoSituacion.INCENDIO, TipoSituacion.ACCIDENTE_VIAL)
    puestos = (Competencia.CONDUCCION, Competencia.RESCATE, Competencia.RESCATE)

    def verificar_vehiculo(self, vehiculo: Vehiculo) -> None:
        vehiculo.verificar_rescate()

    def verificar_equipamiento(self, unidad: Unidad) -> None:
        self._exigir_equipo(unidad, CategoriaEquipo.EQUIPO_DE_RESCATE)


class AsistenciaSanitaria(Mision):
    """§6.3: ambulancia, conductor, un integrante con primeros auxilios y un equipo sanitario."""

    tipo = TipoMision.ASISTENCIA_SANITARIA
    situaciones_admitidas = (TipoSituacion.INUNDACION, TipoSituacion.INCENDIO, TipoSituacion.ACCIDENTE_VIAL)
    puestos = (Competencia.CONDUCCION, Competencia.PRIMEROS_AUXILIOS)

    def verificar_vehiculo(self, vehiculo: Vehiculo) -> None:
        vehiculo.verificar_asistencia()

    def verificar_equipamiento(self, unidad: Unidad) -> None:
        self._exigir_equipo(unidad, CategoriaEquipo.EQUIPO_SANITARIO)
