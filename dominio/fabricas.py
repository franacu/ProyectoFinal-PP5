"""Fábricas: crean vehículos y misiones a partir de su nombre de catálogo (factory simple).

La API y la base guardan el tipo como texto ("ambulancia", "rescate"). Acá un
diccionario traduce ese nombre a la clase del dominio, sin cadenas de if.
Agregar un tipo nuevo es escribir su clase y sumar una línea al diccionario.

Cada clase sabe qué datos usa al crearse (método `crear`): por eso la fábrica no
pregunta "¿es una evacuación?" para decidir si pasa la cantidad de personas.
"""

from dominio.catalogos import CategoriaVehiculo, CondicionOperativa, TipoMision
from dominio.errores import MisionInvalida, RecursoInvalido
from dominio.mision import AsistenciaSanitaria, Evacuacion, Mision, Rescate
from dominio.vehiculos import Ambulancia, TransportePersonas, Vehiculo, VehiculoRescate

CLASE_DE_VEHICULO = {
    CategoriaVehiculo.TRANSPORTE_DE_PERSONAS: TransportePersonas,
    CategoriaVehiculo.VEHICULO_DE_RESCATE: VehiculoRescate,
    CategoriaVehiculo.AMBULANCIA: Ambulancia,
}

CLASE_DE_MISION = {
    TipoMision.EVACUACION: Evacuacion,
    TipoMision.RESCATE: Rescate,
    TipoMision.ASISTENCIA_SANITARIA: AsistenciaSanitaria,
}


def crear_vehiculo(categoria: CategoriaVehiculo, vehiculo_id: str, condicion: CondicionOperativa,
                   capacidad_evacuados: int | None = None) -> Vehiculo:
    if categoria not in CLASE_DE_VEHICULO:
        raise RecursoInvalido(f"Categoría de vehículo desconocida: {categoria!r}")
    clase = CLASE_DE_VEHICULO[categoria]
    return clase.crear(vehiculo_id, condicion, capacidad_evacuados)


def crear_mision(tipo: TipoMision, objetivo: str, cantidad_personas: int | None = None) -> Mision:
    if tipo not in CLASE_DE_MISION:
        raise MisionInvalida(f"Tipo de misión desconocido: {tipo!r}")
    clase = CLASE_DE_MISION[tipo]
    return clase.crear(objetivo, cantidad_personas)
