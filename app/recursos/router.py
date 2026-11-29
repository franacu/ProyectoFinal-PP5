"""Endpoints de recursos. Escriben: responsable de recursos. Consultan: operador, responsable y supervisor.

| Método | Ruta                                              | Caso de uso                      |
|--------|---------------------------------------------------|----------------------------------|
| GET    | /bases · POST /bases                              | Consultar y registrar bases      |
| GET    | /unidades · GET /unidades/{u} · POST /unidades    | Consultar y registrar unidades   |
| POST   | /unidades/{u}/personal                            | Incorporar personal              |
| DELETE | /unidades/{u}/personal/{p}                        | Retirar personal                 |
| PUT    | /unidades/{u}/vehiculo                            | Cambiar el vehículo              |
| PUT    | /unidades/{u}/vehiculo/condicion                  | Condición del vehículo           |
| POST   | /unidades/{u}/equipamiento                        | Incorporar equipo                |
| DELETE | /unidades/{u}/equipamiento/{e}                    | Retirar equipo                   |
| PUT    | /unidades/{u}/equipamiento/{e}/condicion          | Condición de un equipo           |
| PUT    | /unidades/{u}/condicion                           | Condición de servicio (§8.4)     |
"""

from typing import Annotated

from fastapi import APIRouter, Depends, status

from app.auth.dependencies import requiere
from app.auth.usuario import Perfil, Usuario
from app.dependencies import servicio_de_recursos
from app.recursos.schemas import (
    BaseDTO,
    CondicionOperativaCambio,
    CondicionServicioCambio,
    EquipoDTO,
    PersonaDTO,
    UnidadCrear,
    UnidadDetalle,
    VehiculoDTO,
)
from app.recursos.service import ServicioRecursos

Servicio = Annotated[ServicioRecursos, Depends(servicio_de_recursos)]
Responsable = Annotated[Usuario, Depends(requiere(Perfil.RESPONSABLE_RECURSOS))]
Consulta = Annotated[Usuario, Depends(requiere(Perfil.OPERADOR, Perfil.RESPONSABLE_RECURSOS, Perfil.SUPERVISOR))]
_CREADO = status.HTTP_201_CREATED


class Router:
    def __init__(self) -> None:
        rutas = self.router = APIRouter(tags=["recursos"])
        rutas.add_api_route("/bases", self.bases, methods=["GET"])
        rutas.add_api_route("/bases", self.registrar_base, methods=["POST"], status_code=_CREADO)
        rutas.add_api_route("/unidades", self.unidades, methods=["GET"])
        rutas.add_api_route("/unidades", self.registrar_unidad, methods=["POST"], status_code=_CREADO)
        rutas.add_api_route("/unidades/{unidad_id}", self.unidad, methods=["GET"])
        rutas.add_api_route("/unidades/{unidad_id}/personal", self.incorporar_personal, methods=["POST"])
        rutas.add_api_route("/unidades/{unidad_id}/personal/{persona_id}", self.retirar_personal, methods=["DELETE"])
        rutas.add_api_route("/unidades/{unidad_id}/vehiculo", self.cambiar_vehiculo, methods=["PUT"])
        rutas.add_api_route("/unidades/{unidad_id}/vehiculo/condicion", self.condicion_vehiculo, methods=["PUT"])
        rutas.add_api_route("/unidades/{unidad_id}/equipamiento", self.incorporar_equipo, methods=["POST"])
        rutas.add_api_route("/unidades/{unidad_id}/equipamiento/{equipo_id}", self.retirar_equipo, methods=["DELETE"])
        rutas.add_api_route("/unidades/{unidad_id}/equipamiento/{equipo_id}/condicion", self.condicion_equipo,
                        methods=["PUT"])
        rutas.add_api_route("/unidades/{unidad_id}/condicion", self.cambiar_condicion, methods=["PUT"])

    # ── Consultas ──────────────────────────────────────────────

    def bases(self, servicio: Servicio, usuario: Consulta) -> list[BaseDTO]:
        return [BaseDTO.desde_dominio(base) for base in servicio.bases()]

    def unidades(self, servicio: Servicio, usuario: Consulta) -> list[UnidadDetalle]:
        return [UnidadDetalle.desde_dominio(unidad) for unidad in servicio.unidades()]

    def unidad(self, unidad_id: str, servicio: Servicio, usuario: Consulta) -> UnidadDetalle:
        return UnidadDetalle.desde_dominio(servicio.unidad(unidad_id))

    # ── Altas ──────────────────────────────────────────────────

    def registrar_base(self, datos: BaseDTO, servicio: Servicio, usuario: Responsable) -> BaseDTO:
        return BaseDTO.desde_dominio(servicio.registrar_base(datos.id, datos.nombre, datos.ubicacion.a_dominio()))

    def registrar_unidad(self, datos: UnidadCrear, servicio: Servicio, usuario: Responsable) -> UnidadDetalle:
        unidad = servicio.registrar_unidad(
            usuario.id, datos.id, datos.base_id, datos.jefe.a_dominio(), datos.vehiculo.a_dominio(),
            tuple([persona.a_dominio() for persona in datos.personal]),
            tuple([equipo.a_dominio() for equipo in datos.equipamiento]))
        return UnidadDetalle.desde_dominio(unidad)

    # ── Composición y condición ────────────────────────────────

    def incorporar_personal(self, unidad_id: str, datos: PersonaDTO, servicio: Servicio,
                            usuario: Responsable) -> UnidadDetalle:
        return UnidadDetalle.desde_dominio(servicio.incorporar_personal(usuario.id, unidad_id, datos.a_dominio()))

    def retirar_personal(self, unidad_id: str, persona_id: str, servicio: Servicio,
                         usuario: Responsable) -> UnidadDetalle:
        return UnidadDetalle.desde_dominio(servicio.retirar_personal(usuario.id, unidad_id, persona_id))

    def cambiar_vehiculo(self, unidad_id: str, datos: VehiculoDTO, servicio: Servicio,
                         usuario: Responsable) -> UnidadDetalle:
        return UnidadDetalle.desde_dominio(servicio.cambiar_vehiculo(usuario.id, unidad_id, datos.a_dominio()))

    def condicion_vehiculo(self, unidad_id: str, datos: CondicionOperativaCambio, servicio: Servicio,
                           usuario: Responsable) -> UnidadDetalle:
        return UnidadDetalle.desde_dominio(servicio.cambiar_condicion_vehiculo(usuario.id, unidad_id, datos.condicion))

    def incorporar_equipo(self, unidad_id: str, datos: EquipoDTO, servicio: Servicio,
                          usuario: Responsable) -> UnidadDetalle:
        return UnidadDetalle.desde_dominio(servicio.incorporar_equipo(usuario.id, unidad_id, datos.a_dominio()))

    def retirar_equipo(self, unidad_id: str, equipo_id: str, servicio: Servicio, usuario: Responsable) -> UnidadDetalle:
        return UnidadDetalle.desde_dominio(servicio.retirar_equipo(usuario.id, unidad_id, equipo_id))

    def condicion_equipo(self, unidad_id: str, equipo_id: str, datos: CondicionOperativaCambio,
                         servicio: Servicio, usuario: Responsable) -> UnidadDetalle:
        return UnidadDetalle.desde_dominio(
            servicio.cambiar_condicion_equipo(usuario.id, unidad_id, equipo_id, datos.condicion))

    def cambiar_condicion(self, unidad_id: str, datos: CondicionServicioCambio, servicio: Servicio,
                          usuario: Responsable) -> UnidadDetalle:
        return UnidadDetalle.desde_dominio(servicio.cambiar_condicion(usuario.id, unidad_id, datos.condicion))
