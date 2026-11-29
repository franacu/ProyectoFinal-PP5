"""Traducción de los errores del dominio a respuestas HTTP.

El dominio no sabe nada de HTTP: lanza sus propias excepciones. Acá se decide qué
código recibe el cliente. Cada familia de errores tiene su manejador:

| Error del dominio                                  | Código | Significado                      |
|----------------------------------------------------|--------|----------------------------------|
| NoEncontrado (y sus subclases)                     | 404    | El recurso no existe             |
| NotaDeOtroAutor, NoEsJefeDeLaUnidad                | 403    | Existe, pero no le corresponde   |
| AvisoNoPendiente, EmergenciaCerrada, Mision…       | 409    | Choca con el estado actual       |
| Cualquier otro ErrorDeDominio                      | 422    | Datos que violan una regla       |
| EsquemaIncompatible (persistencia)                 | 500    | Documento ilegible en la base    |

FastAPI elige solo el manejador más específico: un UnidadOcupada usa el de 409,
aunque también sea un ErrorDeDominio (422). Por eso no hace falta ningún if.
"""

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from app.auth.usuario import AccesoDenegado
from app.internal.esquema import EsquemaIncompatible
from dominio import errores

# Errores que significan "existe, pero no le corresponde a este usuario" (403).
ERRORES_PROHIBIDO = (
    errores.NotaDeOtroAutor,
    errores.NoEsJefeDeLaUnidad,
)

# Errores que significan "choca con el estado actual" (409).
ERRORES_DE_CONFLICTO = (
    errores.AvisoNoPendiente,
    errores.EmergenciaCerrada,
    errores.UnidadComprometida,
    errores.AsignacionRechazada,
    errores.MisionEnEstadoInvalido,
    errores.MisionSinConcluir,
    errores.SinMisionExitosa,
    errores.RecursoDuplicado,
)


def _respuesta(codigo_http: int, error: Exception) -> JSONResponse:
    """Privada: el cuerpo de todas las respuestas de error. "error" lleva el nombre de la excepción."""
    return JSONResponse(status_code=codigo_http,
                        content={"detail": str(error), "error": error.__class__.__name__})


def _no_encontrado(_request: Request, error: errores.ErrorDeDominio) -> JSONResponse:
    """Privada."""
    return _respuesta(status.HTTP_404_NOT_FOUND, error)


def _prohibido(_request: Request, error: Exception) -> JSONResponse:
    """Privada: el recurso existe pero no le corresponde al usuario."""
    return _respuesta(status.HTTP_403_FORBIDDEN, error)


def _conflicto(_request: Request, error: errores.ErrorDeDominio) -> JSONResponse:
    """Privada."""
    return _respuesta(status.HTTP_409_CONFLICT, error)


def _dato_invalido(_request: Request, error: errores.ErrorDeDominio) -> JSONResponse:
    """Privada."""
    return _respuesta(status.HTTP_422_UNPROCESSABLE_CONTENT, error)


def _esquema_incompatible(_request: Request, error: EsquemaIncompatible) -> JSONResponse:
    """Privada: un documento guardado que este código no sabe leer."""
    return _respuesta(status.HTTP_500_INTERNAL_SERVER_ERROR, error)


def registrar_manejadores(aplicacion: FastAPI) -> None:
    aplicacion.add_exception_handler(errores.ErrorDeDominio, _dato_invalido)
    aplicacion.add_exception_handler(errores.NoEncontrado, _no_encontrado)
    for clase_de_error in ERRORES_PROHIBIDO:
        aplicacion.add_exception_handler(clase_de_error, _prohibido)
    for clase_de_error in ERRORES_DE_CONFLICTO:
        aplicacion.add_exception_handler(clase_de_error, _conflicto)
    aplicacion.add_exception_handler(AccesoDenegado, _prohibido)
    aplicacion.add_exception_handler(EsquemaIncompatible, _esquema_incompatible)
