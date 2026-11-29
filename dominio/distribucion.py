"""Distribución de personas distintas sobre los puestos de una misión (§5.3, §8.2).

El sistema NO asigna nominalmente cada persona a un puesto: solo verifica que
EXISTA una forma de repartirlas sin repetir a nadie. Se busca probando opciones
(retroceso); las unidades son chicas (pocas personas, pocos puestos).

Ejemplo (PV07): Ana (conducción + rescate), Bruno (conducción) y Carla (rescate)
cubren [conducción, rescate, rescate]: Bruno conduce, Ana y Carla rescatan.
"""



def existe_distribucion(puestos: tuple, personas: tuple):
    if len(puestos) == 0:
        return True
    primer_puesto = puestos[0]
    puestos_restantes = puestos[1:]
    for indice in range(len(personas)):
        persona = personas[indice]
        if persona.tiene(primer_puesto):
            personas_restantes = _sin_la_persona(personas, indice)
            if existe_distribucion(puestos_restantes, personas_restantes):
                return True
    return False


def _sin_la_persona(personas: tuple, indice: int):
    return personas[:indice] + personas[indice + 1:]
