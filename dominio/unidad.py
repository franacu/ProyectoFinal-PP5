"""Unidad de respuesta (§5.2, §8.4).

Decisiones:
- La CONDICIÓN DE SERVICIO (habilitada / en mantenimiento / fuera de servicio) es un
  State: cada condición decide si la unidad puede recibir una misión.
- El COMPROMISO con una misión es otra cosa (§8.4): se guarda aparte y se consulta
  con operaciones, no con un booleano expuesto.
- Una unidad comprometida no se modifica administrativamente: todos los mutadores
  empiezan por `_exigir_modificable()` (falla antes de tocar nada).
- La asignación se verifica acá, delegando en la misión: la misión sabe qué pide
  (vehículo, puestos, equipo) y la unidad sabe qué tiene.
- Las altas y cambios de recursos deben pasar por Flota, que es quien garantiza que
  ninguna persona, vehículo o equipo esté en dos unidades (§5.2).
"""

from __future__ import annotations  # permite nombrar una clase antes de definirla (p. ej. "Mision")

from abc import ABC, abstractmethod
from datetime import datetime

from dominio.catalogos import CategoriaEquipo, CondicionOperativa, CondicionServicio
from dominio.equipamiento import Equipo
from dominio.errores import (
    NoEncontrado,
    NoEsJefeDeLaUnidad,
    RecursoDuplicado,
    RecursoInvalido,
    UnidadComprometida,
    UnidadNoHabilitada,
    UnidadOcupada,
)
from dominio.historial import Operacion, Registro
from dominio.personal import Persona
from dominio.vehiculos import Vehiculo
from dominio.valores import hay_texto


# ── Condición de servicio (State) ─────────────────────────────

class _Condicion(ABC):
    """Privada. Cada condición de servicio decide si la unidad puede recibir una misión."""

    nombre: CondicionServicio

    @abstractmethod
    def verificar_habilitada(self) -> None:
        """No hace nada si la unidad puede recibir misiones; si no, lanza UnidadNoHabilitada."""


class _Habilitada(_Condicion):
    nombre = CondicionServicio.HABILITADA

    def verificar_habilitada(self) -> None:
        pass


class _EnMantenimiento(_Condicion):
    nombre = CondicionServicio.EN_MANTENIMIENTO

    def verificar_habilitada(self) -> None:
        raise UnidadNoHabilitada("La unidad está en mantenimiento")


class _FueraDeServicio(_Condicion):
    nombre = CondicionServicio.FUERA_DE_SERVICIO

    def verificar_habilitada(self) -> None:
        raise UnidadNoHabilitada("La unidad está fuera de servicio")


# Privado: qué clase de condición corresponde a cada nombre guardado (factory simple).
_CLASE_DE_CONDICION = {
    CondicionServicio.HABILITADA: _Habilitada,
    CondicionServicio.EN_MANTENIMIENTO: _EnMantenimiento,
    CondicionServicio.FUERA_DE_SERVICIO: _FueraDeServicio,
}


# ── Entidad ───────────────────────────────────────────────────

class Unidad:
    def __init__(
        self,
        unidad_id: str,
        base_id: str,
        jefe: Persona,
        vehiculo: Vehiculo,
        personal: tuple[Persona, ...] = (),
        equipamiento: tuple[Equipo, ...] = (),
    ) -> None:
        if not hay_texto(unidad_id) or not hay_texto(base_id):
            raise RecursoInvalido("La unidad necesita identificación y base operativa")
        if jefe is None or vehiculo is None:
            raise RecursoInvalido("La unidad necesita un jefe y un vehículo")
        # El jefe integra la dotación: se guarda junto con el resto del personal.
        dotacion = [jefe]
        for persona in personal:
            dotacion.append(persona)
        # Diccionarios por id: así "¿esta persona está en la unidad?" es preguntar por la clave.
        personal_por_id: dict[str, Persona] = {}
        for persona in dotacion:
            if persona.id in personal_por_id:
                raise RecursoDuplicado("Una persona no puede figurar dos veces en la unidad")
            personal_por_id[persona.id] = persona
        equipamiento_por_id: dict[str, Equipo] = {}
        for equipo in equipamiento:
            if equipo.id in equipamiento_por_id:
                raise RecursoDuplicado("Un equipo no puede figurar dos veces en la unidad")
            equipamiento_por_id[equipo.id] = equipo
        self._id = unidad_id
        self._base_id = base_id
        self._jefe_id = jefe.id
        self._personal = personal_por_id
        self._vehiculo = vehiculo
        self._equipamiento = equipamiento_por_id
        self._condicion: _Condicion = _Habilitada()
        self._mision_id: str | None = None
        self._registros: list[Registro] = []

    @classmethod
    def restaurar(
        cls,
        *,
        unidad_id: str,
        base_id: str,
        jefe: Persona,
        vehiculo: Vehiculo,
        personal: tuple[Persona, ...],
        equipamiento: tuple[Equipo, ...],
        condicion: CondicionServicio,
        mision_comprometida_id: str | None,
        registros: tuple[Registro, ...],
    ) -> Unidad:
        """Reconstruye una unidad guardada. Recibe solo objetos del dominio.

        La lectura de la base la resuelve el esquema de persistencia. `personal` es la
        dotación sin el jefe (el jefe se pasa aparte, como en el constructor).
        """
        if condicion not in _CLASE_DE_CONDICION:
            raise RecursoInvalido(f"Condición de servicio desconocida: {condicion!r}")
        unidad = cls(unidad_id, base_id, jefe, vehiculo, personal, equipamiento)
        unidad._condicion = _CLASE_DE_CONDICION[condicion]()
        unidad._mision_id = mision_comprometida_id
        unidad._registros = list(registros)
        return unidad

    # ── Lectura ────────────────────────────────────────────────

    @property
    def id(self) -> str:
        return self._id

    @property
    def base_id(self) -> str:
        return self._base_id

    @property
    def jefe(self) -> Persona:
        return self._personal[self._jefe_id]

    @property
    def personal(self) -> tuple[Persona, ...]:
        """Toda la dotación, jefe incluido (se cuenta una sola vez)."""
        return tuple(self._personal.values())

    @property
    def vehiculo(self) -> Vehiculo:
        return self._vehiculo

    @property
    def equipamiento(self) -> tuple[Equipo, ...]:
        return tuple(self._equipamiento.values())

    @property
    def condicion(self) -> CondicionServicio:
        return self._condicion.nombre

    @property
    def mision_comprometida_id(self) -> str | None:
        """Id de la misión que la reserva o la ejecuta; None si está libre."""
        return self._mision_id

    @property
    def registros(self) -> tuple[Registro, ...]:
        return tuple(self._registros)

    def tiene_persona(self, persona_id: str) -> bool:
        return persona_id in self._personal

    def usa_vehiculo(self, vehiculo_id: str) -> bool:
        return self._vehiculo.id == vehiculo_id

    def tiene_equipo(self, equipo_id: str) -> bool:
        return equipo_id in self._equipamiento

    def tiene_equipo_operativo(self, categoria: CategoriaEquipo) -> bool:
        for equipo in self._equipamiento.values():
            if equipo.categoria is categoria and equipo.operativo:
                return True
        return False

    # ── Compromiso con misiones (§8.2, §8.3) ───────────────────

    def comprometer(self, mision: "Mision") -> None:  # "Mision" entre comillas: mision.py importa este archivo
        """Verifica TODAS las condiciones (§8.2, en orden) y recién después se reserva.

        Si algo falla se lanza el motivo y la unidad queda exactamente como estaba.
        """
        self._condicion.verificar_habilitada()               # 1. habilitada (no en mantenimiento)
        if self._mision_id is not None:                      # 2. libre (sin otra misión)
            raise UnidadOcupada(f"La unidad {self._id} ya tiene la misión {self._mision_id}")
        self._vehiculo.verificar_operativo()                 # 3. vehículo operativo
        mision.verificar_vehiculo(self._vehiculo)            # 4. vehículo adecuado para la misión
        mision.verificar_personal(self.personal)             # 5. personas distintas para cada puesto
        mision.verificar_equipamiento(self)                  # 6. equipo operativo requerido
        self._mision_id = mision.id                          # 7. recién ahora se reserva

    def liberar(self, mision_id: str) -> None:
        """Recupera la disponibilidad (misión finalizada, cancelada, rechazada o reasignada)."""
        if self._mision_id != mision_id:
            raise UnidadComprometida(f"La unidad {self._id} no está comprometida con la misión {mision_id}")
        self._mision_id = None

    def exigir_jefe(self, persona_id: str) -> None:
        if persona_id != self._jefe_id:
            raise NoEsJefeDeLaUnidad(f"El usuario no es el jefe de la unidad {self._id}")

    # ── Administración de recursos (§2.4) ──────────────────────
    # Todas empiezan por _exigir_modificable(): si la unidad está comprometida, nada cambia.

    def incorporar_personal(self, persona: Persona, actor_id: str, fecha_hora: datetime) -> None:
        self._exigir_modificable()
        if persona.id in self._personal:
            raise RecursoDuplicado(f"{persona.id} ya integra la unidad")
        registro = Registro(actor_id, fecha_hora, Operacion.PERSONAL_INCORPORADO,
                            recursos=[self._id, persona.id])
        self._personal[persona.id] = persona
        self._registros.append(registro)

    def retirar_personal(self, persona_id: str, actor_id: str, fecha_hora: datetime) -> None:
        self._exigir_modificable()
        if persona_id not in self._personal:
            raise NoEncontrado(f"{persona_id} no integra la unidad")
        if persona_id == self._jefe_id:
            raise RecursoInvalido("El jefe no se retira: la unidad siempre necesita jefe")
        registro = Registro(actor_id, fecha_hora, Operacion.PERSONAL_RETIRADO,
                            recursos=[self._id, persona_id])
        del self._personal[persona_id]
        self._registros.append(registro)

    def cambiar_vehiculo(self, vehiculo: Vehiculo, actor_id: str, fecha_hora: datetime) -> None:
        self._exigir_modificable()
        registro = Registro(actor_id, fecha_hora, Operacion.VEHICULO_CAMBIADO,
                            recursos=[self._id, vehiculo.id],
                            detalle={"vehiculo_anterior": self._vehiculo.id})
        self._vehiculo = vehiculo
        self._registros.append(registro)

    def cambiar_condicion_vehiculo(self, condicion: CondicionOperativa, actor_id: str,
                                   fecha_hora: datetime) -> None:
        self._exigir_modificable()
        vehiculo_nuevo = self._vehiculo.con_condicion(condicion)  # valida la condición antes de tocar
        registro = Registro(actor_id, fecha_hora, Operacion.VEHICULO_CONDICION_CAMBIADA,
                            recursos=[self._id, vehiculo_nuevo.id], detalle={"condicion": condicion.value})
        self._vehiculo = vehiculo_nuevo
        self._registros.append(registro)

    def incorporar_equipo(self, equipo: Equipo, actor_id: str, fecha_hora: datetime) -> None:
        self._exigir_modificable()
        if equipo.id in self._equipamiento:
            raise RecursoDuplicado(f"{equipo.id} ya integra la unidad")
        registro = Registro(actor_id, fecha_hora, Operacion.EQUIPO_INCORPORADO,
                            recursos=[self._id, equipo.id])
        self._equipamiento[equipo.id] = equipo
        self._registros.append(registro)

    def retirar_equipo(self, equipo_id: str, actor_id: str, fecha_hora: datetime) -> None:
        self._exigir_modificable()
        if equipo_id not in self._equipamiento:
            raise NoEncontrado(f"{equipo_id} no integra la unidad")
        registro = Registro(actor_id, fecha_hora, Operacion.EQUIPO_RETIRADO,
                            recursos=[self._id, equipo_id])
        del self._equipamiento[equipo_id]
        self._registros.append(registro)

    def cambiar_condicion_equipo(self, equipo_id: str, condicion: CondicionOperativa, actor_id: str,
                                 fecha_hora: datetime) -> None:
        self._exigir_modificable()
        if equipo_id not in self._equipamiento:
            raise NoEncontrado(f"{equipo_id} no integra la unidad")
        equipo_nuevo = self._equipamiento[equipo_id].con_condicion(condicion)  # valida antes de tocar
        registro = Registro(actor_id, fecha_hora, Operacion.EQUIPO_CONDICION_CAMBIADA,
                            recursos=[self._id, equipo_id], detalle={"condicion": condicion.value})
        self._equipamiento[equipo_id] = equipo_nuevo
        self._registros.append(registro)

    def declarar_en_mantenimiento(self, actor_id: str, fecha_hora: datetime) -> None:
        self._cambiar_condicion(_EnMantenimiento(), actor_id, fecha_hora)

    def declarar_fuera_de_servicio(self, actor_id: str, fecha_hora: datetime) -> None:
        self._cambiar_condicion(_FueraDeServicio(), actor_id, fecha_hora)

    def restablecer_servicio(self, actor_id: str, fecha_hora: datetime) -> None:
        self._cambiar_condicion(_Habilitada(), actor_id, fecha_hora)

    def cambiar_condicion_de_servicio(self, condicion: CondicionServicio, actor_id: str,
                                      fecha_hora: datetime) -> None:
        """La misma operación que las tres anteriores, eligiendo la condición por su nombre."""
        if condicion not in _CLASE_DE_CONDICION:
            raise RecursoInvalido(f"Condición de servicio desconocida: {condicion!r}")
        self._cambiar_condicion(_CLASE_DE_CONDICION[condicion](), actor_id, fecha_hora)

    def registrar_alta(self, actor_id: str, fecha_hora: datetime) -> None:
        """La flota la llama al incorporar la unidad: deja el primer registro de su historial."""
        registro = Registro(actor_id, fecha_hora, Operacion.UNIDAD_REGISTRADA,
                            recursos=[self._id], detalle={"base": self._base_id})
        self._registros.append(registro)

    # ── Privados ───────────────────────────────────────────────

    def _cambiar_condicion(self, condicion_nueva: _Condicion, actor_id: str, fecha_hora: datetime) -> None:
        """Privado."""
        self._exigir_modificable()
        registro = Registro(actor_id, fecha_hora, Operacion.UNIDAD_CONDICION_CAMBIADA,
                            recursos=[self._id],
                            detalle={"anterior": self._condicion.nombre.value,
                                     "nueva": condicion_nueva.nombre.value})
        self._condicion = condicion_nueva
        self._registros.append(registro)

    def _exigir_modificable(self) -> None:
        """Privado: una unidad comprometida con una misión no se modifica (§8.4)."""
        if self._mision_id is not None:
            raise UnidadComprometida(
                f"La unidad {self._id} está comprometida con la misión {self._mision_id}: no se modifica")
