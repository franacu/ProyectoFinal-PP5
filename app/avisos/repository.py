"""Contrato del repositorio de avisos y su versión en memoria (para tests y demos)."""

from typing import Protocol

from dominio.aviso import Aviso, EstadoAviso


class RepositorioAvisos(Protocol):
    def guardar(self, aviso: Aviso) -> None: ...

    def obtener(self, aviso_id: str) -> Aviso | None: ...

    def listar(self, estado: EstadoAviso | None = None) -> list[Aviso]: ...


class RepositorioAvisosEnMemoria:
    def __init__(self) -> None:
        self._avisos: dict[str, Aviso] = {}

    def guardar(self, aviso: Aviso) -> None:
        self._avisos[aviso.id] = aviso

    def obtener(self, aviso_id: str) -> Aviso | None:
        return self._avisos.get(aviso_id)

    def listar(self, estado: EstadoAviso | None = None) -> list[Aviso]:
        """Los avisos (todos, o solo los del estado pedido), del más antiguo al más nuevo."""
        avisos = []
        for aviso in self._avisos.values():
            if estado is None or aviso.estado is estado:
                avisos.append(aviso)
        return sorted(avisos, key=_fecha_de_registro)


def _fecha_de_registro(aviso: Aviso):
    """Privada: criterio de orden que usa sorted()."""
    return aviso.registrado_en
