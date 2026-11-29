"""DTO de la API de emergencias y misiones."""

from datetime import datetime

from pydantic import BaseModel, Field

from app.internal.schemas import GravedadDTO, RegistroDetalle, UbicacionDTO
from dominio.catalogos import ResultadoMision, TipoMision, TipoSituacion
from dominio.emergencia import Emergencia, EstadoEmergencia
from dominio.mision import EstadoMision, VistaMision

# ── Entrada ───────────────────────────────────────────────────


class MisionCrear(BaseModel):
    tipo: TipoMision = Field(examples=["rescate"])
    objetivo: str = Field(examples=["Rescatar a dos personas atrapadas en el primer piso"])
    cantidad_personas: int | None = Field(default=None, description="Obligatoria solo para evacuación")


class AsignacionCrear(BaseModel):
    unidad_id: str = Field(examples=["U-rescate-1"])


class RechazoCrear(BaseModel):
    justificacion: str = Field(examples=["La unidad está atendiendo un desperfecto mecánico"])


class NovedadCrear(BaseModel):
    texto: str = Field(examples=["Se rescató a la primera persona"])


class FinalizacionCrear(BaseModel):
    resultado: ResultadoMision = Field(examples=["satisfactorio"])
    tareas: str = Field(examples=["Rescate de dos personas y traslado al centro de salud"])


# ── Salida ────────────────────────────────────────────────────


class NovedadDetalle(BaseModel):
    jefe_id: str
    texto: str
    fecha_hora: datetime


class ResultadoDetalle(BaseModel):
    resultado: ResultadoMision
    tareas: str
    fecha_hora: datetime


class MisionDetalle(BaseModel):
    id: str
    tipo: TipoMision
    objetivo: str
    estado: EstadoMision
    unidad_id: str | None
    cantidad_personas: int | None = None
    novedades: list[NovedadDetalle]
    resultado: ResultadoDetalle | None

    @staticmethod
    def desde_dominio(mision: VistaMision) -> "MisionDetalle":
        return MisionDetalle(
            id=mision.id,
            tipo=mision.tipo,
            objetivo=mision.objetivo,
            estado=mision.estado,
            unidad_id=mision.unidad_id,
            cantidad_personas=mision.cantidad_personas,
            novedades=_novedades_detalle(mision),
            resultado=_resultado_detalle(mision),
        )


class MisionDelJefe(MisionDetalle):
    """Lo que ve el jefe de su misión: también dónde es y de qué se trata (§2.3)."""

    emergencia_id: str
    ubicacion: UbicacionDTO
    tipo_situacion: TipoSituacion

    @staticmethod
    def desde(emergencia: Emergencia, mision: VistaMision) -> "MisionDelJefe":
        return MisionDelJefe(
            id=mision.id,
            tipo=mision.tipo,
            objetivo=mision.objetivo,
            estado=mision.estado,
            unidad_id=mision.unidad_id,
            cantidad_personas=mision.cantidad_personas,
            novedades=_novedades_detalle(mision),
            resultado=_resultado_detalle(mision),
            emergencia_id=emergencia.id,
            ubicacion=UbicacionDTO.desde_dominio(emergencia.ubicacion),
            tipo_situacion=emergencia.tipo,
        )


def _novedades_detalle(mision: VistaMision) -> list[NovedadDetalle]:
    """Privada."""
    novedades = []
    for novedad in mision.novedades:
        novedades.append(NovedadDetalle(jefe_id=novedad.jefe_id, texto=novedad.texto,
                                        fecha_hora=novedad.fecha_hora))
    return novedades


def _resultado_detalle(mision: VistaMision) -> ResultadoDetalle | None:
    """Privada."""
    if mision.resultado is None:
        return None
    return ResultadoDetalle(resultado=mision.resultado.resultado, tareas=mision.resultado.tareas,
                            fecha_hora=mision.resultado.fecha_hora)


class EmergenciaDetalle(BaseModel):
    id: str
    aviso_id: str
    reportante_id: str
    ubicacion: UbicacionDTO
    tipo: TipoSituacion
    gravedad: GravedadDTO
    creada_en: datetime
    estado: EstadoEmergencia
    misiones: list[MisionDetalle]
    registros: list[RegistroDetalle]

    @staticmethod
    def desde_dominio(emergencia: Emergencia) -> "EmergenciaDetalle":
        return EmergenciaDetalle(
            id=emergencia.id,
            aviso_id=emergencia.aviso_id,
            reportante_id=emergencia.reportante_id,
            ubicacion=UbicacionDTO.desde_dominio(emergencia.ubicacion),
            tipo=emergencia.tipo,
            gravedad=GravedadDTO.desde_dominio(emergencia.gravedad),
            creada_en=emergencia.creada_en,
            estado=emergencia.estado,
            misiones=[MisionDetalle.desde_dominio(mision) for mision in emergencia.misiones],
            registros=[RegistroDetalle.desde_dominio(registro) for registro in emergencia.registros],
        )


class EmergenciaResumen(BaseModel):
    """Lo que ve el reportante de la emergencia originada por su aviso (§2.1)."""

    id: str
    tipo: TipoSituacion
    gravedad: GravedadDTO
    ubicacion: UbicacionDTO
    estado: EstadoEmergencia

    @staticmethod
    def desde_dominio(emergencia: Emergencia) -> "EmergenciaResumen":
        return EmergenciaResumen(id=emergencia.id, tipo=emergencia.tipo, gravedad=GravedadDTO.desde_dominio(emergencia.gravedad),
                   ubicacion=UbicacionDTO.desde_dominio(emergencia.ubicacion), estado=emergencia.estado)
