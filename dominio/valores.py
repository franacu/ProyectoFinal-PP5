"""Valores y validaciones compartidas por todo el dominio.

Ubicacion vive acá (y no en aviso.py) para que Aviso y Emergencia la usen
sin importarse entre sí.
"""

from dominio.errores import DatoDeAvisoInvalido


def hay_texto(valor):
    if not valor:
        return False
    return not valor.isspace()


def es_entero_positivo(valor):
    if valor is None or valor is True or valor is False:
        return False
    try:
        entero = int(valor)
    except (TypeError, ValueError):
        return False
    return entero == valor and entero > 0


class Ubicacion:
    """Objeto valor: se valida al crearse y después no cambia (solo tiene propiedades de lectura)."""

    def __init__(self, direccion: str, localidad: str):
        if not hay_texto(direccion) or not hay_texto(localidad):
            raise DatoDeAvisoInvalido("La ubicación necesita dirección y localidad")
        self._direccion = direccion
        self._localidad = localidad

    # @property: lectura de los atributos privados; desde afuera no se pueden cambiar.
    @property
    def direccion(self):
        return self._direccion

    @property
    def localidad(self):
        return self._localidad
