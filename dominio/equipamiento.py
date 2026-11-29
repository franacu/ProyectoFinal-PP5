"""Equipamiento especializado (§5.5)."""

from dominio.catalogos import CategoriaEquipo, CondicionOperativa
from dominio.errores import RecursoInvalido
from dominio.valores import hay_texto


class Equipo:
    """Un elemento de equipamiento. Se valida al crearse y después no cambia."""

    def __init__(self, equipo_id: str, categoria: CategoriaEquipo,
                 condicion: CondicionOperativa = CondicionOperativa.OPERATIVO) -> None:
        if not hay_texto(equipo_id):
            raise RecursoInvalido("El equipo necesita identificación")
        if not CategoriaEquipo.contiene(categoria):
            raise RecursoInvalido("Categoría de equipo fuera de catálogo")
        if not CondicionOperativa.contiene(condicion):
            raise RecursoInvalido("Condición de equipo fuera de catálogo")
        self._id = equipo_id
        self._categoria = categoria
        self._condicion = condicion

    @property
    def id(self) -> str:
        return self._id

    @property
    def categoria(self) -> CategoriaEquipo:
        return self._categoria

    @property
    def condicion(self) -> CondicionOperativa:
        return self._condicion

    @property
    def operativo(self) -> bool:
        return self._condicion is CondicionOperativa.OPERATIVO

    def con_condicion(self, condicion: CondicionOperativa) -> "Equipo":
        """Devuelve un equipo nuevo, igual a este pero con otra condición. Este no cambia."""
        return Equipo(self._id, self._categoria, condicion)
