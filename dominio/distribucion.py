"""Distribución de personas distintas sobre los puestos de una misión (§5.3, §8.2).

El sistema NO asigna nominalmente cada persona a un puesto: solo verifica que
EXISTA una forma de repartirlas sin repetir a nadie. Se busca probando opciones
(retroceso); las unidades son chicas (pocas personas, pocos puestos).

Ejemplo (PV07): Ana (conducción + rescate), Bruno (conducción) y Carla (rescate)
cubren [conducción, rescate, rescate]: Bruno conduce, Ana y Carla rescatan.
"""

from dominio.catalogos import Competencia
from dominio.personal import Persona


def existe_distribucion(puestos: tuple[Competencia, ...], personas: tuple[Persona, ...]) -> bool:
    """Verdadero si cada puesto puede ocuparlo una persona distinta con esa competencia.

    Cómo piensa: toma el primer puesto y prueba con cada persona que sabe hacerlo.
    Para cada prueba, se pregunta lo mismo con los puestos que quedan y las personas
    que quedan (sin la elegida). Si alguna prueba funciona, existe la distribución.
    """
    if len(puestos) == 0:
        return True                      # no quedan puestos por cubrir
    primer_puesto = puestos[0]
    puestos_restantes = puestos[1:]
    for indice in range(len(personas)):
        persona = personas[indice]
        if persona.tiene(primer_puesto):
            personas_restantes = _sin_la_persona(personas, indice)
            if existe_distribucion(puestos_restantes, personas_restantes):
                return True
    return False                         # nadie pudo cubrir el primer puesto


def _sin_la_persona(personas: tuple[Persona, ...], indice: int) -> tuple[Persona, ...]:
    """Privada: las mismas personas, sin la que está en la posición `indice`."""
    return personas[:indice] + personas[indice + 1:]
