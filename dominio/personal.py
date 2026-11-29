"""Personal operativo (§5.3)."""

from dominio.catalogos import Competencia
from dominio.errores import RecursoInvalido
from dominio.valores import hay_texto


class Persona:
    """Una persona del personal: identificación, nombre y una o varias competencias.

    Se valida al crearse y después no cambia (solo tiene propiedades de lectura).
    """

    def __init__(self, persona_id: str, nombre: str, competencias) -> None:
        if not hay_texto(persona_id) or not hay_texto(nombre):
            raise RecursoInvalido("La persona necesita identificación y nombre")
        competencias = tuple(competencias)  # acepta lista o tupla y la guarda como tupla
        if len(competencias) == 0:
            raise RecursoInvalido("La persona necesita al menos una competencia")
        for competencia in competencias:
            if not Competencia.contiene(competencia):
                raise RecursoInvalido(f"Competencia fuera de catálogo: {competencia!r}")
        self._id = persona_id
        self._nombre = nombre
        self._competencias = competencias

    @property
    def id(self) -> str:
        return self._id

    @property
    def nombre(self) -> str:
        return self._nombre

    @property
    def competencias(self) -> tuple[Competencia, ...]:
        return self._competencias

    def tiene(self, competencia: Competencia) -> bool:
        return competencia in self._competencias
