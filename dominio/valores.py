"""Valores y validaciones compartidas por todo el dominio.

Ubicacion vive acá (y no en aviso.py) para que Aviso y Emergencia la usen
sin importarse entre sí.
"""

from dominio.errores import DatoDeAvisoInvalido


def hay_texto(valor) -> bool:
    """Verdadero si hay texto con contenido. Rechaza None, "" y un texto con solo espacios."""
    if not valor:
        return False
    return not valor.isspace()


def es_entero_positivo(valor) -> bool:
    """Verdadero para 1, 2, 3... Rechaza 0, negativos, decimales, textos, None, True y False."""
    if valor is None or valor is True or valor is False:
        return False
    try:
        entero = int(valor)
    except (TypeError, ValueError):
        return False
    # int("8") da 8, pero "8" no es igual a 8; int(2.5) da 2, pero 2.5 no es igual a 2.
    return entero == valor and entero > 0


class Ubicacion:
    """Objeto valor: se valida al crearse y después no cambia (solo tiene propiedades de lectura)."""

    def __init__(self, direccion: str, localidad: str) -> None:
        if not hay_texto(direccion) or not hay_texto(localidad):
            raise DatoDeAvisoInvalido("La ubicación necesita dirección y localidad")
        self._direccion = direccion
        self._localidad = localidad

    @property
    def direccion(self) -> str:
        return self._direccion

    @property
    def localidad(self) -> str:
        return self._localidad
