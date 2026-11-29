"""Esquema de persistencia de la emergencia: documento de Mongo ⇄ Emergencia.

Historia de versiones del documento:
- Versión 1: datos de la emergencia y su historial.
- Versión 2: agrega "misiones" (al leer una versión 1 se le agrega una lista vacía).
- Versión 3: la cantidad de personas de la misión se guarda como "cantidad_personas"
  (en la versión 2 estaba dentro de "datos_del_tipo").
En los tres casos el dominio no cambió: solo cambió la forma del documento.

    {
      "_id": "…", "version": 3,
      "aviso_id": "…", "reportante_id": "…",
      "ubicacion": {"direccion": "…", "localidad": "…"},
      "tipo": "incendio", "gravedad": "alta",
      "creada_en": <fecha>, "estado": "abierta",
      "misiones": [{"_id", "tipo", "objetivo", "estado", "unidad_id",
                    "cantidad_personas": 30 | null,
                    "novedades": [...], "resultado": null | {...}}],
      "registros": [ … ]
    }

Una misión guarda solo el identificador de su unidad. Al leer, la unidad se busca en
la flota ya cargada, para que la misión y la flota compartan el mismo objeto.
"""

from collections.abc import Mapping

from app.internal.esquema import (
    fecha_desde_documento,
    migrar,
    registro_a_documento,
    registro_desde_documento,
    ubicacion_a_documento,
    ubicacion_desde_documento,
)
from dominio.catalogos import Gravedad, ResultadoMision, TipoMision, TipoSituacion
from dominio.emergencia import Emergencia, EstadoEmergencia
from dominio.errores import NoEncontrado
from dominio.fabricas import CLASE_DE_MISION
from dominio.mision import EstadoMision, Mision, Novedad, Resultado, VistaMision
from dominio.unidad import Unidad

VERSION_ESQUEMA = 3


def _de_v1_a_v2(documento: dict) -> dict:
    """Privada: la versión 1 no tenía misiones."""
    documento["misiones"] = []
    return documento


def _de_v2_a_v3(documento: dict) -> dict:
    """Privada: la versión 2 guardaba la cantidad de personas dentro de "datos_del_tipo"."""
    misiones_migradas = []
    for mision in documento["misiones"]:
        mision_migrada = dict(mision)                   # copia: el documento original no se toca
        datos_del_tipo = mision_migrada.pop("datos_del_tipo", {})
        mision_migrada["cantidad_personas"] = datos_del_tipo.get("cantidad_personas")
        misiones_migradas.append(mision_migrada)
    documento["misiones"] = misiones_migradas
    return documento


_MIGRACIONES = {1: _de_v1_a_v2, 2: _de_v2_a_v3}  # privado: versión de origen → función que la migra


def _novedad_a_documento(novedad: Novedad) -> dict:
    """Privada."""
    return {"jefe_id": novedad.jefe_id, "texto": novedad.texto, "fecha_hora": novedad.fecha_hora}


def _novedad_desde_documento(documento: Mapping) -> Novedad:
    """Privada."""
    return Novedad(documento["jefe_id"], documento["texto"], fecha_desde_documento(documento["fecha_hora"]))


def _resultado_a_documento(resultado: Resultado | None) -> dict | None:
    """Privada."""
    if resultado is None:
        return None
    return {"resultado": resultado.resultado.value, "tareas": resultado.tareas,
            "fecha_hora": resultado.fecha_hora}


def _resultado_desde_documento(documento: Mapping | None) -> Resultado | None:
    """Privada."""
    if documento is None:
        return None
    return Resultado(ResultadoMision(documento["resultado"]), documento["tareas"],
                     fecha_desde_documento(documento["fecha_hora"]))


def _mision_a_documento(mision: VistaMision) -> dict:
    """Privada."""
    return {
        "_id": mision.id,
        "tipo": mision.tipo.value,
        "objetivo": mision.objetivo,
        "estado": mision.estado.value,
        "unidad_id": mision.unidad_id,
        "cantidad_personas": mision.cantidad_personas,
        "novedades": [_novedad_a_documento(novedad) for novedad in mision.novedades],
        "resultado": _resultado_a_documento(mision.resultado),
    }


def _mision_desde_documento(documento: Mapping, unidades: Mapping[str, Unidad]) -> Mision:
    """Privada. La unidad se toma de la flota ya cargada (el mismo objeto, no una copia)."""
    unidad = None
    unidad_id = documento.get("unidad_id")
    if unidad_id is not None:
        if unidad_id not in unidades:
            raise NoEncontrado(f"La misión {documento['_id']} referencia la unidad inexistente {unidad_id}")
        unidad = unidades[unidad_id]
    novedades = [_novedad_desde_documento(novedad) for novedad in documento.get("novedades", [])]
    clase = CLASE_DE_MISION[TipoMision(documento["tipo"])]
    return clase.restaurar(
        mision_id=documento["_id"],
        objetivo=documento["objetivo"],
        cantidad_personas=documento.get("cantidad_personas"),
        estado=EstadoMision(documento["estado"]),
        unidad=unidad,
        novedades=tuple(novedades),
        resultado=_resultado_desde_documento(documento.get("resultado")),
    )


def a_documento(emergencia: Emergencia) -> dict:
    return {
        "_id": emergencia.id,
        "version": VERSION_ESQUEMA,
        "aviso_id": emergencia.aviso_id,
        "reportante_id": emergencia.reportante_id,
        "ubicacion": ubicacion_a_documento(emergencia.ubicacion),
        "tipo": emergencia.tipo.value,
        "gravedad": emergencia.gravedad.name.lower(),
        "creada_en": emergencia.creada_en,
        "estado": emergencia.estado.value,
        "misiones": [_mision_a_documento(mision) for mision in emergencia.misiones],
        "registros": [registro_a_documento(registro) for registro in emergencia.registros],
    }


def desde_documento(documento: Mapping, unidades: Mapping[str, Unidad] | None = None) -> Emergencia:
    """`unidades`: las unidades de la flota cargada, por id (necesarias si hay misiones asignadas)."""
    if unidades is None:
        unidades = {}
    documento = migrar(documento, VERSION_ESQUEMA, _MIGRACIONES, "emergencias")
    registros = [registro_desde_documento(registro) for registro in documento["registros"]]
    misiones = [_mision_desde_documento(mision, unidades) for mision in documento["misiones"]]
    return Emergencia.restaurar(
        emergencia_id=documento["_id"],
        aviso_id=documento["aviso_id"],
        reportante_id=documento["reportante_id"],
        ubicacion=ubicacion_desde_documento(documento["ubicacion"]),
        tipo=TipoSituacion(documento["tipo"]),
        gravedad=Gravedad[documento["gravedad"].upper()],
        creada_en=fecha_desde_documento(documento["creada_en"]),
        estado=EstadoEmergencia(documento["estado"]),
        registros=tuple(registros),
        misiones=tuple(misiones),
    )
