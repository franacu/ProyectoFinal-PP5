"""Esquemas de persistencia de bases y unidades: documento de Mongo ⇄ dominio.

Versión 1 de la unidad:

    {
      "_id": "U-1", "version": 1, "base_id": "B-1",
      "jefe": {"id", "nombre", "competencias": [...]},
      "personal": [ ...personas, sin el jefe... ],
      "vehiculo": {"id", "categoria", "condicion", "capacidad_evacuados"?},
      "equipamiento": [{"id", "categoria", "condicion"}],
      "condicion": "habilitada", "mision_comprometida_id": null | "…",
      "registros": [ … ]
    }
"""

from collections.abc import Mapping

from app.internal.esquema import (
    migrar,
    registro_a_documento,
    registro_desde_documento,
    ubicacion_a_documento,
    ubicacion_desde_documento,
)
from dominio.catalogos import CategoriaEquipo, CategoriaVehiculo, Competencia, CondicionOperativa, CondicionServicio
from dominio.equipamiento import Equipo
from dominio.fabricas import crear_vehiculo
from dominio.flota import BaseOperativa
from dominio.personal import Persona
from dominio.unidad import Unidad
from dominio.vehiculos import Vehiculo

VERSION_BASE = 1
VERSION_UNIDAD = 1
_MIGRACIONES_BASE: dict = {}    # privado
_MIGRACIONES_UNIDAD: dict = {}  # privado


# ── Piezas ────────────────────────────────────────────────────

def persona_a_documento(persona: Persona) -> dict:
    competencias = []
    for competencia in persona.competencias:
        competencias.append(competencia.value)
    return {"id": persona.id, "nombre": persona.nombre, "competencias": competencias}


def persona_desde_documento(documento: Mapping) -> Persona:
    competencias = []
    for nombre_de_competencia in documento["competencias"]:
        competencias.append(Competencia(nombre_de_competencia))
    return Persona(documento["id"], documento["nombre"], competencias)


def vehiculo_a_documento(vehiculo: Vehiculo) -> dict:
    documento = {"id": vehiculo.id, "categoria": vehiculo.categoria.value, "condicion": vehiculo.condicion.value}
    if vehiculo.capacidad_evacuados is not None:       # solo el transporte de personas la tiene
        documento["capacidad_evacuados"] = vehiculo.capacidad_evacuados
    return documento


def vehiculo_desde_documento(documento: Mapping) -> Vehiculo:
    return crear_vehiculo(
        CategoriaVehiculo(documento["categoria"]),
        documento["id"],
        CondicionOperativa(documento["condicion"]),
        documento.get("capacidad_evacuados"),           # None si el vehículo no la tiene
    )


def equipo_a_documento(equipo: Equipo) -> dict:
    return {"id": equipo.id, "categoria": equipo.categoria.value, "condicion": equipo.condicion.value}


def equipo_desde_documento(documento: Mapping) -> Equipo:
    return Equipo(documento["id"], CategoriaEquipo(documento["categoria"]), CondicionOperativa(documento["condicion"]))


# ── Base operativa ────────────────────────────────────────────

def base_a_documento(base: BaseOperativa) -> dict:
    return {"_id": base.id, "version": VERSION_BASE, "nombre": base.nombre,
            "ubicacion": ubicacion_a_documento(base.ubicacion)}


def base_desde_documento(documento: Mapping) -> BaseOperativa:
    documento = migrar(documento, VERSION_BASE, _MIGRACIONES_BASE, "bases")
    return BaseOperativa(documento["_id"], documento["nombre"], ubicacion_desde_documento(documento["ubicacion"]))


# ── Unidad ────────────────────────────────────────────────────

def unidad_a_documento(unidad: Unidad) -> dict:
    personal_sin_el_jefe = []
    for persona in unidad.personal:
        if persona.id != unidad.jefe.id:                # el jefe se guarda aparte, en "jefe"
            personal_sin_el_jefe.append(persona_a_documento(persona))
    return {
        "_id": unidad.id,
        "version": VERSION_UNIDAD,
        "base_id": unidad.base_id,
        "jefe": persona_a_documento(unidad.jefe),
        "personal": personal_sin_el_jefe,
        "vehiculo": vehiculo_a_documento(unidad.vehiculo),
        "equipamiento": [equipo_a_documento(equipo) for equipo in unidad.equipamiento],
        "condicion": unidad.condicion.value,
        "mision_comprometida_id": unidad.mision_comprometida_id,
        "registros": [registro_a_documento(registro) for registro in unidad.registros],
    }


def unidad_desde_documento(documento: Mapping) -> Unidad:
    documento = migrar(documento, VERSION_UNIDAD, _MIGRACIONES_UNIDAD, "unidades")
    personal = [persona_desde_documento(persona) for persona in documento["personal"]]
    equipamiento = [equipo_desde_documento(equipo) for equipo in documento["equipamiento"]]
    registros = [registro_desde_documento(registro) for registro in documento["registros"]]
    return Unidad.restaurar(
        unidad_id=documento["_id"],
        base_id=documento["base_id"],
        jefe=persona_desde_documento(documento["jefe"]),
        vehiculo=vehiculo_desde_documento(documento["vehiculo"]),
        personal=tuple(personal),
        equipamiento=tuple(equipamiento),
        condicion=CondicionServicio(documento["condicion"]),
        mision_comprometida_id=documento.get("mision_comprometida_id"),
        registros=tuple(registros),
    )
