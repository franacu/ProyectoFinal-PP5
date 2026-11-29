"""Flota: bases operativas y unidades de respuesta (§5.1, §5.2).

Es la raíz de consistencia de los recursos porque la regla "una persona, vehículo o
equipo no puede estar en dos unidades" involucra a TODAS las unidades: ninguna unidad
puede garantizarla sola.
"""

from datetime import datetime

from dominio.equipamiento import Equipo
from dominio.errores import NoEncontrado, RecursoDuplicado, RecursoInvalido
from dominio.personal import Persona
from dominio.unidad import Unidad
from dominio.valores import Ubicacion, hay_texto
from dominio.vehiculos import Vehiculo


class BaseOperativa:
    """Lugar físico donde tienen asiento las unidades (§5.1). Se valida al crearse y no cambia."""

    def __init__(self, base_id: str, nombre: str, ubicacion: Ubicacion) -> None:
        if not hay_texto(base_id) or not hay_texto(nombre) or ubicacion is None:
            raise RecursoInvalido("La base necesita identificación, nombre y ubicación")
        self._id = base_id
        self._nombre = nombre
        self._ubicacion = ubicacion

    @property
    def id(self) -> str:
        return self._id

    @property
    def nombre(self) -> str:
        return self._nombre

    @property
    def ubicacion(self) -> Ubicacion:
        return self._ubicacion


class Flota:
    def __init__(self) -> None:
        self._bases: dict[str, BaseOperativa] = {}   # clave: id de la base
        self._unidades: dict[str, Unidad] = {}       # clave: id de la unidad

    @classmethod
    def restaurar(cls, bases: tuple[BaseOperativa, ...], unidades: tuple[Unidad, ...]) -> "Flota":
        """Reconstruye la flota guardada verificando otra vez la unicidad de recursos (§5.2)."""
        flota = cls()
        for base in bases:
            flota.registrar_base(base)
        for unidad in unidades:
            if unidad.base_id not in flota._bases:
                raise NoEncontrado(f"No existe la base {unidad.base_id}")
            if unidad.id in flota._unidades:
                raise RecursoDuplicado(f"Ya existe la unidad {unidad.id}")
            for persona in unidad.personal:
                flota._exigir_persona_libre(persona.id, None)
            flota._exigir_vehiculo_libre(unidad.vehiculo.id, None)
            for equipo in unidad.equipamiento:
                flota._exigir_equipo_libre(equipo.id, None)
            flota._unidades[unidad.id] = unidad
        return flota

    # ── Consulta ───────────────────────────────────────────────

    @property
    def bases(self) -> tuple[BaseOperativa, ...]:
        return tuple(self._bases.values())

    @property
    def unidades(self) -> tuple[Unidad, ...]:
        return tuple(self._unidades.values())

    def unidad(self, unidad_id: str) -> Unidad:
        if unidad_id not in self._unidades:
            raise NoEncontrado(f"No existe la unidad {unidad_id}")
        return self._unidades[unidad_id]

    def unidades_de(self, base_id: str) -> tuple[Unidad, ...]:
        unidades_de_la_base = []
        for unidad in self._unidades.values():
            if unidad.base_id == base_id:
                unidades_de_la_base.append(unidad)
        return tuple(unidades_de_la_base)

    # ── Altas ──────────────────────────────────────────────────

    def registrar_base(self, base: BaseOperativa) -> None:
        if base.id in self._bases:
            raise RecursoDuplicado(f"Ya existe la base {base.id}")
        self._bases[base.id] = base

    def incorporar_unidad(self, unidad: Unidad, actor_id: str, fecha_hora: datetime) -> None:
        if unidad.base_id not in self._bases:
            raise NoEncontrado(f"No existe la base {unidad.base_id}")
        if unidad.id in self._unidades:
            raise RecursoDuplicado(f"Ya existe la unidad {unidad.id}")
        for persona in unidad.personal:
            self._exigir_persona_libre(persona.id, None)
        self._exigir_vehiculo_libre(unidad.vehiculo.id, None)
        for equipo in unidad.equipamiento:
            self._exigir_equipo_libre(equipo.id, None)
        unidad.registrar_alta(actor_id, fecha_hora)  # si falla, la flota no cambió
        self._unidades[unidad.id] = unidad

    # ── Cambios que necesitan mirar a las demás unidades ───────

    def incorporar_personal(self, unidad_id: str, persona: Persona, actor_id: str, fecha_hora: datetime) -> None:
        unidad = self.unidad(unidad_id)
        self._exigir_persona_libre(persona.id, unidad_id)
        unidad.incorporar_personal(persona, actor_id, fecha_hora)

    def cambiar_vehiculo(self, unidad_id: str, vehiculo: Vehiculo, actor_id: str, fecha_hora: datetime) -> None:
        unidad = self.unidad(unidad_id)
        self._exigir_vehiculo_libre(vehiculo.id, unidad_id)
        unidad.cambiar_vehiculo(vehiculo, actor_id, fecha_hora)

    def incorporar_equipo(self, unidad_id: str, equipo: Equipo, actor_id: str, fecha_hora: datetime) -> None:
        unidad = self.unidad(unidad_id)
        self._exigir_equipo_libre(equipo.id, unidad_id)
        unidad.incorporar_equipo(equipo, actor_id, fecha_hora)

    # ── Unicidad entre unidades (§5.2) ─────────────────────────
    # `salvo_unidad_id`: la unidad que se está modificando no se compara consigo misma.

    def _exigir_persona_libre(self, persona_id: str, salvo_unidad_id: str | None) -> None:
        """Privado: lanza RecursoDuplicado si la persona ya integra OTRA unidad."""
        for unidad in self._unidades.values():
            if unidad.id != salvo_unidad_id and unidad.tiene_persona(persona_id):
                raise RecursoDuplicado(f"{persona_id} ya integra la unidad {unidad.id}")

    def _exigir_vehiculo_libre(self, vehiculo_id: str, salvo_unidad_id: str | None) -> None:
        """Privado: lanza RecursoDuplicado si el vehículo ya está en OTRA unidad."""
        for unidad in self._unidades.values():
            if unidad.id != salvo_unidad_id and unidad.usa_vehiculo(vehiculo_id):
                raise RecursoDuplicado(f"El vehículo {vehiculo_id} ya está en la unidad {unidad.id}")

    def _exigir_equipo_libre(self, equipo_id: str, salvo_unidad_id: str | None) -> None:
        """Privado: lanza RecursoDuplicado si el equipo ya está en OTRA unidad."""
        for unidad in self._unidades.values():
            if unidad.id != salvo_unidad_id and unidad.tiene_equipo(equipo_id):
                raise RecursoDuplicado(f"El equipo {equipo_id} ya está en la unidad {unidad.id}")
