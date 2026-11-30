"""Graba ejecuciones REALES del backend para el sitio del recorrido.

Uso (desde la raíz del repositorio, con Keycloak levantado en localhost:8080):
    uv run python docs/recorrido/generador/grabar.py
    uv run python docs/recorrido/generador/procesar.py
    uv run python docs/recorrido/generador/armar.py


Levanta la aplicación verdadera (crear_aplicacion) con repositorios Mongo sobre
mongomock, pide tokens reales a Keycloak y hace pedidos HTTP con TestClient.
Mientras tanto, sys.settrace registra cada línea ejecutada de app/ y dominio/,
con los valores de las variables, y se registra cada operación sobre la base.

Salida: un JSON con, por cada pedido, la lista de eventos en orden.
"""

import json
import os
import sys
import threading
from datetime import UTC, datetime, timedelta
from enum import Enum
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[3]   # la raíz del repositorio
SALIDA = Path(__file__).resolve().parent / "salida"
sys.path.insert(0, str(RAIZ))
os.environ.setdefault("KEYCLOAK_URL", "http://localhost:8080")

import mongomock  # noqa: E402
import httpx  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.main import crear_aplicacion  # noqa: E402
from app.semilla import cargar  # noqa: E402
from app.recursos.mongo_repository import RepositorioFlotaMongo  # noqa: E402
from tests.conftest import repositorios_mongo  # noqa: E402

KEYCLOAK = "http://localhost:8080/realms/crce/protocol/openid-connect/token"
CARPETAS = (str(RAIZ / "app"), str(RAIZ / "dominio"))


# ── Cómo se muestra un valor ──────────────────────────────────

def mostrar(valor, profundidad=0):
    if valor is None or valor is True or valor is False:
        return repr(valor)
    if isinstance(valor, Enum):
        return f"{type(valor).__name__}.{valor.name}"
    if isinstance(valor, (int, float)):
        return repr(valor)
    if isinstance(valor, str):
        texto = valor if len(valor) <= 48 else valor[:45] + "…"
        return repr(texto)
    if isinstance(valor, datetime):
        return valor.strftime("%H:%M")
    if isinstance(valor, (list, tuple)):
        abre, cierra = ("[", "]") if isinstance(valor, list) else ("(", ")")
        if profundidad > 0 or len(valor) > 3:
            return f"{abre}{len(valor)} elementos{cierra}"
        return abre + ", ".join(mostrar(v, 1) for v in valor) + cierra
    if isinstance(valor, dict):
        claves = list(valor)[:4]
        if profundidad > 0:
            return "{" + ", ".join(claves) + ("…" if len(valor) > 4 else "") + "}"
        return "{" + ", ".join(f"{k}: {mostrar(valor[k], 1)}" for k in claves) + ("…" if len(valor) > 4 else "") + "}"
    nombre = type(valor).__name__
    if nombre.startswith("_"):
        return nombre + "()"                    # estados y asignaciones: _Pendiente(), _SinUnidad()
    identificador = None
    try:
        identificador = object.__getattribute__(valor, "_id")
    except AttributeError:
        pass
    if isinstance(identificador, str):
        if len(identificador) > 14:
            identificador = identificador[:8] + "…"          # los uuid se acortan; "U-rescate-1" no
        return f"{nombre}(id={identificador!r})"
    return nombre


def capa_de(archivo: str) -> str:
    ruta = archivo.replace(str(RAIZ) + "/", "")
    if ruta.startswith("dominio/"):
        return "dominio"
    if ruta.startswith("app/auth/"):
        return "seguridad"
    if ruta.endswith("router.py"):
        return "router"
    if ruta.endswith("schemas.py"):
        return "dto"
    if ruta.endswith("service.py"):
        return "servicio"
    if ruta.endswith("mongo_repository.py"):
        return "repositorio"
    if "esquema" in ruta:
        return "esquema"
    if ruta.endswith("errores_http.py"):
        return "errores"
    return "app"


# ── Grabador ──────────────────────────────────────────────────

class Grabador:
    def __init__(self) -> None:
        self.eventos = []
        self.activo = False

    def _evento(self, **datos):
        self.eventos.append(datos)

    def rastrear(self, frame, evento, argumento):
        if not self.activo:
            return None
        archivo = frame.f_code.co_filename
        if not archivo.startswith(CARPETAS):
            return None
        ruta = archivo.replace(str(RAIZ) + "/", "")
        funcion = frame.f_code.co_qualname
        if evento == "call":
            argumentos = {}
            for nombre in frame.f_code.co_varnames[:frame.f_code.co_argcount + frame.f_code.co_kwonlyargcount]:
                if nombre in frame.f_locals:
                    argumentos[nombre] = mostrar(frame.f_locals[nombre])
            self._evento(tipo="llamada", archivo=ruta, linea=frame.f_lineno, funcion=funcion,
                         capa=capa_de(archivo), valores=argumentos)
        elif evento == "line":
            valores = {}
            for nombre, valor in frame.f_locals.items():
                if not nombre.startswith("__"):
                    valores[nombre] = mostrar(valor)
            self._evento(tipo="linea", archivo=ruta, linea=frame.f_lineno, funcion=funcion,
                         capa=capa_de(archivo), valores=valores)
        elif evento == "return":
            self._evento(tipo="retorno", archivo=ruta, linea=frame.f_lineno, funcion=funcion,
                         capa=capa_de(archivo), valor=mostrar(argumento))
        elif evento == "exception":
            clase, error, _ = argumento
            self._evento(tipo="excepcion", archivo=ruta, linea=frame.f_lineno, funcion=funcion,
                         capa=capa_de(archivo), error=clase.__name__, mensaje=str(error))
        return self.rastrear


GRABADOR = Grabador()


def _limpiar(documento):
    """Documento de Mongo listo para JSON (fechas como texto)."""
    if isinstance(documento, dict):
        return {k: _limpiar(v) for k, v in documento.items()}
    if isinstance(documento, list):
        return [_limpiar(v) for v in documento]
    if isinstance(documento, datetime):
        return documento.strftime("%Y-%m-%d %H:%M")
    return documento


def _envolver_coleccion():
    """Cada operación sobre Mongo queda registrada como un evento 'base'."""
    Coleccion = mongomock.collection.Collection
    original_replace = Coleccion.replace_one
    original_find_one = Coleccion.find_one
    original_find = Coleccion.find

    def replace_one(self, filtro, documento, *args, **kwargs):
        estaba = GRABADOR.activo
        GRABADOR.activo = False                       # lo de adentro de mongomock no se graba
        anterior = original_find_one(self, filtro)
        resultado = original_replace(self, filtro, documento, *args, **kwargs)
        GRABADOR.activo = estaba
        if GRABADOR.activo:
            GRABADOR._evento(tipo="base", operacion="replace_one", coleccion=self.name,
                             filtro=_limpiar(filtro), documento=_limpiar(documento),
                             anterior=_limpiar(anterior), nuevo=anterior is None)
        return resultado

    def find_one(self, filtro=None, *args, **kwargs):
        estaba = GRABADOR.activo
        GRABADOR.activo = False
        resultado = original_find_one(self, filtro, *args, **kwargs)
        GRABADOR.activo = estaba
        if GRABADOR.activo:
            GRABADOR._evento(tipo="base", operacion="find_one", coleccion=self.name,
                             filtro=_limpiar(filtro), documento=_limpiar(resultado))
        return resultado

    def find(self, filtro=None, *args, **kwargs):
        estaba = GRABADOR.activo
        GRABADOR.activo = False
        cursor = original_find(self, filtro, *args, **kwargs)
        cantidad = len(list(original_find(self, filtro)))
        GRABADOR.activo = estaba
        if GRABADOR.activo:
            GRABADOR._evento(tipo="base", operacion="find", coleccion=self.name, filtro=_limpiar(filtro),
                             cantidad=cantidad)
        return cursor

    Coleccion.replace_one = replace_one
    Coleccion.find_one = find_one
    Coleccion.find = find


class Reloj:
    def __init__(self):
        self.ahora = datetime(2026, 12, 2, 9, 0, tzinfo=UTC)

    def __call__(self):
        self.ahora += timedelta(minutes=1)
        return self.ahora


# ── Sesión ────────────────────────────────────────────────────

class Sesion:
    def __init__(self):
        _envolver_coleccion()
        self.base = mongomock.MongoClient(tz_aware=True)["crce"]
        cargar(RepositorioFlotaMongo(self.base))         # bases y unidades de la carga inicial
        self.cliente = TestClient(crear_aplicacion(repositorios_mongo(self.base), Reloj()))
        self.cliente.__enter__()
        self.tokens = {}
        self.pedidos = []

    def token(self, usuario):
        if usuario not in self.tokens:
            respuesta = httpx.post(KEYCLOAK, data={"client_id": "crce-api", "grant_type": "password",
                                                   "username": usuario, "password": "crce2026"}, trust_env=False)
            self.tokens[usuario] = respuesta.json()["access_token"]
        return self.tokens[usuario]

    def colecciones(self):
        estado = {}
        for nombre in ("avisos", "emergencias", "unidades", "bases"):
            estado[nombre] = [_limpiar(d) for d in self.base[nombre].find()]
        return estado

    def pedir(self, clave, usuario, metodo, ruta, cuerpo=None, titulo=""):
        antes = self.colecciones()
        GRABADOR.eventos = []
        GRABADOR.activo = True
        sys.settrace(GRABADOR.rastrear)
        threading.settrace(GRABADOR.rastrear)
        try:
            respuesta = self.cliente.request(metodo, ruta, json=cuerpo,
                                             headers={"Authorization": f"Bearer {self.token(usuario)}"})
        finally:
            GRABADOR.activo = False
            sys.settrace(None)
            threading.settrace(None)
        despues = self.colecciones()
        datos = respuesta.json() if respuesta.content else None
        self.pedidos.append({
            "clave": clave, "titulo": titulo, "usuario": usuario, "metodo": metodo, "ruta": ruta,
            "cuerpo": cuerpo, "codigo": respuesta.status_code, "respuesta": datos,
            "eventos": GRABADOR.eventos, "antes": antes, "despues": despues,
        })
        print(f"{clave:4} {metodo:6} {ruta:60} → {respuesta.status_code}  ({len(GRABADOR.eventos)} eventos)")
        return datos


def grabar_arranque(sesion: Sesion):
    """S0: lo que pasa al arrancar el servidor (uvicorn app.main:app), antes del primer pedido.

    Se usa el camino de producción: crear_aplicacion() sin repositorios, así lifespan se conecta
    a Mongo. El MongoClient de app/internal/database.py se reemplaza por el mongomock de la sesión.
    """
    import app.internal.database as database
    cliente_mongo = sesion.base.client
    database.MongoClient = lambda *argumentos, **opciones: cliente_mongo
    antes = sesion.colecciones()
    GRABADOR.eventos = []
    GRABADOR.activo = True
    sys.settrace(GRABADOR.rastrear)
    threading.settrace(GRABADOR.rastrear)
    try:
        aplicacion = crear_aplicacion()
        cliente = TestClient(aplicacion)
        cliente.__enter__()                            # acá corre lifespan: el arranque
    finally:
        GRABADOR.activo = False
        sys.settrace(None)
        threading.settrace(None)
    estado = {}
    for nombre in ("servicio_avisos", "servicio_emergencias", "servicio_recursos"):
        estado[f"app.state.{nombre}"] = mostrar(getattr(aplicacion.state, nombre))
    cliente.__exit__(None, None, None)
    sesion.pedidos.append({
        "clave": "S0", "titulo": "Arranca el servidor: se crean los servicios", "usuario": None,
        "metodo": "ARRANQUE", "ruta": "uvicorn app.main:app", "cuerpo": None, "codigo": None,
        "respuesta": estado, "arranque": True,
        "eventos": GRABADOR.eventos, "antes": antes, "despues": sesion.colecciones(),
    })
    print(f"S0   arranque ({len(GRABADOR.eventos)} eventos)")


def guion(sesion: Sesion):
    """Los pedidos del recorrido, en el orden de la exposición."""
    p = sesion.pedir
    incendio = {"ubicacion": {"direccion": "Maipú 100", "localidad": "Ushuaia"}, "tipo": "incendio",
                "gravedad_estimada": "media", "descripcion": "Sale humo del primer piso de un edificio"}
    aviso = p("A1", "hospital", "POST", "/avisos", incendio, "El reportante registra un aviso")
    aviso_id = aviso["id"]
    p("A2", "hospital", "POST", f"/avisos/{aviso_id}/notas", {"texto": "Hay dos personas en el balcón"},
      "El reportante agrega una nota")
    emergencia = p("A3", "operador1", "POST", f"/avisos/{aviso_id}/aceptacion",
                   {"tipo": "incendio", "gravedad": "alta"}, "El operador acepta: nace la emergencia")
    p("A4", "operador1", "POST", f"/avisos/{aviso_id}/aceptacion", {"tipo": "incendio", "gravedad": "alta"},
      "Aceptar otra vez: el estado lo rechaza")
    emergencia_id = emergencia["id"]
    mision = p("B1", "operador1", "POST", f"/emergencias/{emergencia_id}/misiones",
               {"tipo": "rescate", "objetivo": "Rescatar a dos personas del balcón"},
               "El operador crea una misión de rescate")
    p("B2", "operador1", "POST", f"/emergencias/{emergencia_id}/misiones",
      {"tipo": "evacuacion", "objetivo": "Evacuar el edificio"},
      "Evacuación sin cantidad de personas: la rechaza el dominio")
    mision_id = mision["id"]
    ruta_mision = f"/emergencias/{emergencia_id}/misiones/{mision_id}"
    p("C0", "recursos1", "PUT", "/unidades/U-rescate-2/condicion", {"condicion": "en_mantenimiento"},
      "El responsable pone en mantenimiento la unidad U-rescate-2")
    p("C1", "operador1", "POST", f"{ruta_mision}/asignacion", {"unidad_id": "U-rescate-2"},
      "Asignar una unidad en mantenimiento")
    p("C2", "operador1", "POST", f"{ruta_mision}/asignacion", {"unidad_id": "U-ambulancia-1"},
      "Asignar una ambulancia a un rescate")
    p("C3", "operador1", "POST", f"{ruta_mision}/asignacion", {"unidad_id": "U-rescate-1"},
      "Asignar la unidad correcta: queda reservada")
    p("C4", "recursos1", "DELETE", "/unidades/U-rescate-1/personal/carla", None,
      "Retirar a Carla de una unidad comprometida")
    p("D1", "diego", "POST", f"{ruta_mision}/inicio", None, "Otro jefe intenta iniciar la misión")
    p("D2", "ana", "POST", f"{ruta_mision}/inicio", None, "La jefa de la unidad inicia la misión")
    p("D3", "ana", "POST", f"{ruta_mision}/novedades", {"texto": "Se rescató a la primera persona"},
      "La jefa registra una novedad")
    p("D4", "ana", "POST", f"{ruta_mision}/finalizacion",
      {"resultado": "satisfactorio", "tareas": "Rescate de dos personas y traslado"},
      "La jefa finaliza: la unidad queda libre")
    p("D5", "supervisor1", "POST", f"/emergencias/{emergencia_id}/cierre", None,
      "El supervisor cierra la emergencia")


if __name__ == "__main__":
    sesion = Sesion()
    grabar_arranque(sesion)
    guion(sesion)
    SALIDA.mkdir(exist_ok=True)
    salida = SALIDA / "ejecucion.json"
    salida.write_text(json.dumps(sesion.pedidos, ensure_ascii=False))
    print("guardado", salida, salida.stat().st_size // 1024, "KB")
