"""Ayuda para los tests: comparar objetos valor por sus datos.

Los objetos valor del dominio (Nota, Descarte, Registro, vehículos...) son clases
comunes: dos objetos distintos con los mismos datos no son "==". Los tests comparan
sus datos (los atributos que guardó el __init__).
"""


def datos(valor):
    """Los datos de un objeto, o de cada objeto de una tupla."""
    if isinstance(valor, tuple):
        return [datos(elemento) for elemento in valor]
    return vars(valor)
