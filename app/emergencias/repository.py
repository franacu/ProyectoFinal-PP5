"""Contrato del repositorio de emergencias y su versión en memoria.

Las misiones de una emergencia apuntan a unidades de la flota. Por eso, al leer, el
repositorio recibe la flota ya cargada: la misión y la flota comparten la misma unidad
y un cambio hecho por una lo ve la otra.
"""

from typing import Protocol

from dominio.emergencia import Emergencia
from dominio.flota import Flota


class RepositorioEmergencias(Protocol):
    def guardar(self, emergencia: Emergencia): ...

    def obtener(self, emergencia_id: str, flota: Flota | None = None): ...

    def listar(self, flota: Flota | None = None): ...


class RepositorioEmergenciasEnMemoria:
    """En memoria las misiones ya apuntan a las unidades de la flota en memoria: `flota` no se usa."""

    def __init__(self):
        self._emergencias: dict = {}

    def guardar(self, emergencia: Emergencia):
        self._emergencias[emergencia.id] = emergencia

    def obtener(self, emergencia_id: str, flota: Flota | None = None):
        return self._emergencias.get(emergencia_id)

    def listar(self, flota: Flota | None = None):
        return list(self._emergencias.values())
