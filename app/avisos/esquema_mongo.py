"""Esquema de persistencia del aviso: documento de Mongo ⇄ Aviso.

Es el único lugar que sabe cómo se ve un aviso guardado. El dominio solo ofrece
`Aviso.restaurar`, que recibe objetos del dominio ya armados (Ubicacion, Nota,
Descarte, Registro); nunca recibe un documento.

Versión 1 del documento:

    {
      "_id": "…", "version": 1,
      "reportante_id": "…",
      "ubicacion": {"direccion": "…", "localidad": "…"},
      "tipo": "incendio", "gravedad_estimada": "alta",
      "descripcion": "…", "registrado_en": <fecha>,
      "estado": "pendiente",
      "notas": [{"autor_id": "…", "texto": "…", "fecha_hora": <fecha>}],
      "descarte": null | {"operador_id": "…", "justificacion": "…", "fecha_hora": <fecha>},
      "registros": [{"actor_id", "fecha_hora", "operacion", "recursos", "detalle"}]
    }

Para cambiar la forma: subir VERSION_ESQUEMA, escribir la migración de la versión
anterior en _MIGRACIONES y adaptar las dos funciones públicas. El dominio no se toca.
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
from dominio.aviso import Aviso, Descarte, EstadoAviso, Nota
from dominio.catalogos import Gravedad, TipoSituacion

VERSION_ESQUEMA = 1

# Privado: migraciones de una versión a la siguiente (todavía no hubo cambios de forma).
_MIGRACIONES: dict = {}


def _nota_a_documento(nota: Nota) -> dict:
    """Privada."""
    return {"autor_id": nota.autor_id, "texto": nota.texto, "fecha_hora": nota.fecha_hora}


def _nota_desde_documento(documento: Mapping) -> Nota:
    """Privada."""
    return Nota(documento["autor_id"], documento["texto"], fecha_desde_documento(documento["fecha_hora"]))


def _descarte_a_documento(descarte: Descarte | None) -> dict | None:
    """Privada."""
    if descarte is None:
        return None
    return {"operador_id": descarte.operador_id, "justificacion": descarte.justificacion,
            "fecha_hora": descarte.fecha_hora}


def _descarte_desde_documento(documento: Mapping | None) -> Descarte | None:
    """Privada."""
    if documento is None:
        return None
    return Descarte(documento["operador_id"], documento["justificacion"],
                    fecha_desde_documento(documento["fecha_hora"]))


def a_documento(aviso: Aviso) -> dict:
    return {
        "_id": aviso.id,
        "version": VERSION_ESQUEMA,
        "reportante_id": aviso.reportante_id,
        "ubicacion": ubicacion_a_documento(aviso.ubicacion),
        "tipo": aviso.tipo.value,
        "gravedad_estimada": aviso.gravedad_estimada.name.lower(),
        "descripcion": aviso.descripcion,
        "registrado_en": aviso.registrado_en,
        "estado": aviso.estado.value,
        "notas": [_nota_a_documento(nota) for nota in aviso.notas],
        "descarte": _descarte_a_documento(aviso.descarte),
        "registros": [registro_a_documento(registro) for registro in aviso.registros],
    }


def desde_documento(documento: Mapping) -> Aviso:
    documento = migrar(documento, VERSION_ESQUEMA, _MIGRACIONES, "avisos")
    notas = [_nota_desde_documento(nota) for nota in documento.get("notas", [])]
    registros = [registro_desde_documento(registro) for registro in documento.get("registros", [])]
    return Aviso.restaurar(
        aviso_id=documento["_id"],
        reportante_id=documento["reportante_id"],
        ubicacion=ubicacion_desde_documento(documento["ubicacion"]),
        tipo=TipoSituacion(documento["tipo"]),
        gravedad_estimada=Gravedad[documento["gravedad_estimada"].upper()],
        descripcion=documento["descripcion"],
        registrado_en=fecha_desde_documento(documento["registrado_en"]),
        estado=EstadoAviso(documento["estado"]),
        notas=tuple(notas),
        descarte=_descarte_desde_documento(documento.get("descarte")),
        registros=tuple(registros),
    )
