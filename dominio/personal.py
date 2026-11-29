"""Personal operativo (§5.3)."""

from dominio.catalogos import Competencia
from dominio.errores import RecursoInvalido
from dominio.valores import hay_texto


class Persona:
    """Una persona del personal: identificación, nombre y una o varias competencias.

    Se valida al crearse y después no cambia (solo tiene propiedades de lectura).
    """

    def __init__(self, persona_id: str, nombre: str, competencias):
        if not hay_texto(persona_id) or not hay_texto(nombre):
            raise RecursoInvalido("La persona necesita identificación y nombre")
        competencias = tuple(competencias)
        if len(competencias) == 0:
            raise RecursoInvalido("La persona necesita al menos una competencia")
        for competencia in competencias:
            if not Competencia.contiene(competencia):
                raise RecursoInvalido(f"Competencia fuera de catálogo: {competencia!r}")
        self._id = persona_id
        self._nombre = nombre
        self._competencias = competencias

    # @property: lectura de los atributos privados; desde afuera no se pueden cambiar.
    @property
    def id(self):
        return self._id

    @property
    def nombre(self):
        return self._nombre

    @property
    def competencias(self):
        return self._competencias

    def tiene(self, competencia: Competencia):
        return competencia in self._competencias
