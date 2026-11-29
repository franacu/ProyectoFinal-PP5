"""Vehículos (§5.4).

Las tres categorías son clases: cada una sabe para qué misiones sirve. La misión
le pregunta "¿servís para evacuar N personas?" y el vehículo contesta (o rechaza)
sin que nadie compare categorías con if.
"""

from abc import ABC

from dominio.catalogos import CategoriaVehiculo, CondicionOperativa
from dominio.errores import RecursoInvalido, VehiculoIncompatible
from dominio.valores import es_entero_positivo, hay_texto


class Vehiculo(ABC):
    """Base de los vehículos. Por defecto un vehículo NO sirve para ninguna misión:
    cada categoría redefine solo lo que habilita."""

    categoria: CategoriaVehiculo  # cada subclase pone la suya

    def __init__(self, vehiculo_id: str, condicion: CondicionOperativa = CondicionOperativa.OPERATIVO) -> None:
        if not hay_texto(vehiculo_id):
            raise RecursoInvalido("El vehículo necesita identificación")
        if not CondicionOperativa.contiene(condicion):
            raise RecursoInvalido("Condición de vehículo fuera de catálogo")
        self._id = vehiculo_id
        self._condicion = condicion

    @classmethod
    def crear(cls, vehiculo_id: str, condicion: CondicionOperativa,
              capacidad_evacuados: int | None) -> "Vehiculo":
        """Crea un vehículo de esta clase. Por defecto la capacidad no se usa;
        TransportePersonas redefine este método porque sí la necesita."""
        return cls(vehiculo_id, condicion)

    @property
    def id(self) -> str:
        return self._id

    @property
    def condicion(self) -> CondicionOperativa:
        return self._condicion

    @property
    def capacidad_evacuados(self) -> int | None:
        """Por defecto un vehículo no tiene capacidad de evacuados (solo el transporte la tiene)."""
        return None

    @property
    def operativo(self) -> bool:
        return self._condicion is CondicionOperativa.OPERATIVO

    def con_condicion(self, condicion: CondicionOperativa) -> "Vehiculo":
        """Devuelve un vehículo nuevo, de la misma clase, con otra condición. Este no cambia."""
        return self.crear(self._id, condicion, self.capacidad_evacuados)

    def verificar_operativo(self) -> None:
        if not self.operativo:
            raise VehiculoIncompatible(f"El vehículo {self._id} está fuera de servicio")

    # ── Por defecto, rechaza todas las misiones ────────────────

    def verificar_evacuacion(self, cantidad_personas: int) -> None:
        raise VehiculoIncompatible(f"Un vehículo de {self.categoria.value} no sirve para evacuar")

    def verificar_rescate(self) -> None:
        raise VehiculoIncompatible(f"Un vehículo de {self.categoria.value} no sirve para rescatar")

    def verificar_asistencia(self) -> None:
        raise VehiculoIncompatible(f"Un vehículo de {self.categoria.value} no sirve para asistencia sanitaria")


class TransportePersonas(Vehiculo):
    """Capacidad en personas evacuadas, sin contar a la dotación (§5.4)."""

    categoria = CategoriaVehiculo.TRANSPORTE_DE_PERSONAS

    def __init__(self, vehiculo_id: str, capacidad_evacuados: int,
                 condicion: CondicionOperativa = CondicionOperativa.OPERATIVO) -> None:
        if not es_entero_positivo(capacidad_evacuados):
            raise RecursoInvalido("La capacidad de evacuados debe ser un entero positivo")
        super().__init__(vehiculo_id, condicion)
        self._capacidad_evacuados = capacidad_evacuados

    @classmethod
    def crear(cls, vehiculo_id: str, condicion: CondicionOperativa,
              capacidad_evacuados: int | None) -> "Vehiculo":
        return cls(vehiculo_id, capacidad_evacuados, condicion)

    @property
    def capacidad_evacuados(self) -> int:
        return self._capacidad_evacuados

    def verificar_evacuacion(self, cantidad_personas: int) -> None:
        if cantidad_personas > self._capacidad_evacuados:
            raise VehiculoIncompatible(
                f"Capacidad insuficiente: se necesitan {cantidad_personas} plazas "
                f"y hay {self._capacidad_evacuados}")


class VehiculoRescate(Vehiculo):
    categoria = CategoriaVehiculo.VEHICULO_DE_RESCATE

    def verificar_rescate(self) -> None:
        pass  # sirve para rescatar


class Ambulancia(Vehiculo):
    categoria = CategoriaVehiculo.AMBULANCIA

    def verificar_asistencia(self) -> None:
        pass  # sirve para asistencia sanitaria
