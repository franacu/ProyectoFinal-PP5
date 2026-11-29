"""El usuario autenticado y sus cinco perfiles posibles (§2, §9)."""

from collections.abc import Mapping
from enum import Enum


class Perfil(Enum):
    """Coinciden con los roles del realm `crce` de Keycloak."""

    REPORTANTE = "reportante"
    OPERADOR = "operador"
    JEFE_UNIDAD = "jefe_unidad"
    RESPONSABLE_RECURSOS = "responsable_recursos"
    SUPERVISOR = "supervisor"


class SinPerfil(Exception):
    """El token es válido pero el usuario no tiene ninguno de los cinco perfiles."""


class AccesoDenegado(Exception):
    """El usuario no puede hacer esto: por su perfil o porque el recurso no es suyo (→ 403)."""


class Usuario:
    """Quién hizo el pedido: su nombre de usuario en Keycloak y su único perfil."""

    def __init__(self, usuario_id: str, perfil: Perfil) -> None:
        self._id = usuario_id      # para un jefe, coincide con su id de persona
        self._perfil = perfil

    @property
    def id(self) -> str:
        return self._id

    @property
    def perfil(self) -> Perfil:
        return self._perfil

    @staticmethod
    def desde_token(datos: Mapping) -> "Usuario":
        """Arma el usuario con los datos (claims) de un token ya verificado."""
        roles = datos.get("realm_access", {}).get("roles", [])
        perfiles_del_usuario = []
        for perfil in Perfil:
            if perfil.value in roles:
                perfiles_del_usuario.append(perfil)
        if len(perfiles_del_usuario) != 1:
            raise SinPerfil("El usuario debe tener exactamente uno de los cinco perfiles")
        return Usuario(datos["preferred_username"], perfiles_del_usuario[0])

    def tiene_alguno_de(self, perfiles: tuple[Perfil, ...]) -> bool:
        return self._perfil in perfiles

    def exigir_acceso_a(self, reportante_id: str) -> None:
        """Un reportante solo accede a lo suyo (PV01). Los demás perfiles ya pasaron el control de la ruta."""
        if self._perfil is Perfil.REPORTANTE and reportante_id != self._id:
            raise AccesoDenegado("Solo se pueden consultar los avisos propios")
