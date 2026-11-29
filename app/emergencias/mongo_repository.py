"""Repositorio de emergencias sobre MongoDB (colección `emergencias`)."""

from pymongo.database import Database

from app.emergencias.esquema_mongo import a_documento, desde_documento
from dominio.emergencia import Emergencia
from dominio.flota import Flota


def _unidades_por_id(flota: Flota | None) -> dict:
    """Privada: las unidades de la flota en un diccionario cuya clave es el id."""
    unidades = {}
    if flota is not None:
        for unidad in flota.unidades:
            unidades[unidad.id] = unidad
    return unidades


class RepositorioEmergenciasMongo:
    def __init__(self, base: Database) -> None:
        self._coleccion = base["emergencias"]

    def guardar(self, emergencia: Emergencia) -> None:
        self._coleccion.replace_one({"_id": emergencia.id}, a_documento(emergencia), upsert=True)

    def obtener(self, emergencia_id: str, flota: Flota | None = None) -> Emergencia | None:
        documento = self._coleccion.find_one({"_id": emergencia_id})
        if documento is None:
            return None
        return desde_documento(documento, _unidades_por_id(flota))

    def listar(self, flota: Flota | None = None) -> list[Emergencia]:
        unidades = _unidades_por_id(flota)
        return [desde_documento(documento, unidades) for documento in self._coleccion.find()]
