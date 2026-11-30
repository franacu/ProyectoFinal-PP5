"""Convierte la grabación cruda (cada línea ejecutada) en pasos para explicar.

Regla: las funciones "interesantes" (EXPANDIR) se muestran línea por línea; cualquier
otra función que ellas llamen se resume en UN paso con su valor de retorno real
(y las operaciones de base que hizo adentro). Nada se inventa: todo sale de la grabación.
"""

import ast
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[3]   # la raíz del repositorio
SALIDA = Path(__file__).resolve().parent / "salida"

EXPANDIR = {
    # arranque del servidor (S0)
    "crear_aplicacion", "crear_aplicacion.<locals>.lifespan", "crear_aplicacion.<locals>._instalar_servicios",
    "ConexionMongo.conectar", "Repositorios.__init__", "Router.__init__", "RouterEmergencias.__init__",
    "RepositorioAvisosMongo.__init__", "RepositorioEmergenciasMongo.__init__", "RepositorioFlotaMongo.__init__",
    "ServicioAvisos.__init__", "ServicioEmergencias.__init__", "ServicioRecursos.__init__",
    "registrar_manejadores",
    # condiciones previas: el servicio y el usuario (cada una en sus pasos)
    "servicio_de_avisos", "servicio_de_emergencias", "servicio_de_recursos", "usuario_actual",
    # leer el aviso de Mongo y rearmar el objeto (A2, A3, A4)
    "ServicioAvisos.obtener", "app/avisos/esquema_mongo.py:desde_documento", "Aviso.restaurar",
    # seguridad
    "requiere.<locals>.verificar",
    # router
    "Router.registrar", "Router.agregar_nota", "Router.aceptar", "Router.crear_mision", "Router.asignar",
    "Router.cambiar_condicion", "Router.retirar_personal", "Router.iniciar", "Router.registrar_novedad",
    "Router.finalizar", "Router.cerrar",
    # servicio
    "ServicioAvisos.registrar", "ServicioAvisos.agregar_nota", "ServicioAvisos.aceptar",
    "ServicioEmergencias.crear_mision", "ServicioEmergencias.asignar", "ServicioEmergencias.iniciar",
    "ServicioEmergencias.registrar_novedad", "ServicioEmergencias.finalizar", "ServicioEmergencias.cerrar",
    "ServicioEmergencias._guardar", "ServicioRecursos.cambiar_condicion", "ServicioRecursos.retirar_personal",
    # dominio: avisos y emergencias
    "Aviso.__init__", "Aviso.agregar_nota", "Aviso.aceptar", "Emergencia.__init__",
    "_Pendiente.permitir_nota", "_Pendiente.aceptar", "_Aceptado.aceptar",
    "Emergencia.crear_mision", "Emergencia.asignar_mision", "Emergencia.iniciar_mision",
    "Emergencia.registrar_novedad", "Emergencia.finalizar_mision", "Emergencia.cerrar",
    "_Abierta.permitir_modificaciones", "_Abierta.cerrar",
    # dominio: misiones
    "crear_mision", "Mision.crear", "Evacuacion.crear", "Evacuacion.__init__", "Mision.__init__",
    "Mision.verificar_situacion", "Mision.asignar", "Mision.iniciar", "Mision.registrar_novedad",
    "Mision.finalizar", "Mision.verificar_personal", "Mision._exigir_equipo", "Mision.es_exitosa",
    "Mision.verificar_concluida",
    "_Pendiente.asignar", "_Asignada.iniciar", "_EnEjecucion.permitir_novedad", "_EnEjecucion.finalizar",
    "_Finalizada.verificar_concluida", "_Finalizada.es_exitosa",
    "_ConUnidad.__init__", "_ConUnidad.exigir_jefe", "_ConUnidad.liberar",
    "Rescate.verificar_vehiculo", "Rescate.verificar_equipamiento",
    # dominio: unidad y vehículos
    "Unidad.comprometer", "Unidad.liberar", "Unidad.exigir_jefe", "Unidad.retirar_personal",
    "Unidad._exigir_modificable", "Unidad.cambiar_condicion_de_servicio", "Unidad._cambiar_condicion",
    "Unidad.tiene_equipo_operativo",
    "_Habilitada.verificar_habilitada", "_EnMantenimiento.verificar_habilitada",
    "Vehiculo.verificar_operativo", "Vehiculo.verificar_rescate", "VehiculoRescate.verificar_rescate",
    "Flota.unidad",
    # repositorio
    "RepositorioAvisosMongo.guardar", "RepositorioAvisosMongo.obtener",
    "RepositorioEmergenciasMongo.guardar", "RepositorioEmergenciasMongo.obtener",
    "RepositorioFlotaMongo.guardar_unidad",
    # errores
    "_conflicto", "_dato_invalido", "_prohibido", "_respuesta",
}


# Llamadas que se resumen aunque estén en EXPANDIR, cuando las hace esta función
# (el constructor dentro de restaurar() ya se vio entero en A1).
RESUMIR_DENTRO = {("Aviso.restaurar", "Aviso.__init__")}


def procesar(pedido):
    pasos = []
    pila = []          # marcos abiertos: {"funcion", "expandido", "resumen"}

    def nombres_de_la_pila():
        return [m["funcion"] for m in pila if m["expandido"]]

    def marco_visible():
        for marco in reversed(pila):
            if marco["expandido"]:
                return marco
        return None

    for evento in pedido["eventos"]:
        tipo = evento["tipo"]
        if tipo == "base":
            actual = pila[-1] if pila else None
            if actual is not None and not actual["expandido"] and actual["resumen"] is not None:
                actual["resumen"]["base"].append(evento)
            else:
                pasos.append({"tipo": "base", **{k: v for k, v in evento.items() if k != "tipo"},
                              "pila": nombres_de_la_pila()})
            continue

        if tipo == "llamada":
            padre = pila[-1] if pila else None
            padre_visible = padre is None or padre["expandido"]
            resumida = padre is not None and (padre["funcion"], evento["funcion"]) in RESUMIR_DENTRO
            if padre_visible and not resumida and (evento["funcion"] in EXPANDIR
                                                   or f'{evento["archivo"]}:{evento["funcion"]}' in EXPANDIR):
                pila.append({"funcion": evento["funcion"], "expandido": True, "resumen": None})
                pasos.append({"tipo": "entra", "archivo": evento["archivo"], "linea": evento["linea"],
                              "funcion": evento["funcion"], "capa": evento["capa"],
                              "valores": evento["valores"], "pila": nombres_de_la_pila()})
            elif padre_visible:
                resumen = {"tipo": "resumen", "archivo": evento["archivo"], "linea": evento["linea"],
                           "funcion": evento["funcion"], "capa": evento["capa"],
                           "argumentos": evento["valores"], "valor": None, "error": None, "base": [],
                           "pila": nombres_de_la_pila()}
                pasos.append(resumen)
                pila.append({"funcion": evento["funcion"], "expandido": False, "resumen": resumen})
            else:
                pila.append({"funcion": evento["funcion"], "expandido": False,
                             "resumen": padre["resumen"]})
            continue

        if not pila:
            continue
        actual = pila[-1]
        if tipo == "linea":
            if actual["expandido"]:
                pasos.append({"tipo": "linea", "archivo": evento["archivo"], "linea": evento["linea"],
                              "funcion": evento["funcion"], "capa": evento["capa"],
                              "valores": evento["valores"], "pila": nombres_de_la_pila()})
        elif tipo == "excepcion":
            if actual["expandido"]:
                pasos.append({"tipo": "excepcion", "archivo": evento["archivo"], "linea": evento["linea"],
                              "funcion": evento["funcion"], "capa": evento["capa"],
                              "error": evento["error"], "mensaje": evento["mensaje"],
                              "pila": nombres_de_la_pila()})
            elif actual["resumen"] is not None and actual["resumen"]["error"] is None \
                    and evento["error"] not in ("StopIteration", "GeneratorExit"):
                actual["resumen"]["error"] = {"error": evento["error"], "mensaje": evento["mensaje"]}
        elif tipo == "retorno":
            marco = pila.pop()
            if marco["expandido"]:
                pasos.append({"tipo": "sale", "archivo": evento["archivo"], "linea": evento["linea"],
                              "funcion": evento["funcion"], "capa": evento["capa"],
                              "valor": evento["valor"], "pila": nombres_de_la_pila() + [marco["funcion"]]})
            elif marco["resumen"] is not None and pila and pila[-1]["expandido"] is True \
                    and marco["resumen"]["funcion"] == evento["funcion"]:
                marco["resumen"]["valor"] = evento["valor"]
            elif marco["resumen"] is not None and not pila and marco["resumen"]["funcion"] == evento["funcion"]:
                marco["resumen"]["valor"] = evento["valor"]
    return pasos


_SENTENCIAS = {}
_PROPIEDADES = set()


def _analizar(ruta):
    """Para cada línea, el rango (inicio, fin) de la sentencia simple que la contiene.
    También anota qué funciones son @property (lecturas triviales que no vale la pena mostrar)."""
    if ruta in _SENTENCIAS:
        return _SENTENCIAS[ruta]
    arbol = ast.parse((RAIZ / ruta).read_text())
    rangos = {}
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.stmt) and not isinstance(nodo, (ast.FunctionDef, ast.ClassDef, ast.If,
                                                                ast.For, ast.While, ast.Try, ast.With)):
            for linea in range(nodo.lineno, nodo.end_lineno + 1):
                anterior = rangos.get(linea)
                if anterior is None or anterior[1] - anterior[0] > nodo.end_lineno - nodo.lineno:
                    rangos[linea] = (nodo.lineno, nodo.end_lineno)
        if isinstance(nodo, (ast.If, ast.While)):
            fin = nodo.test.end_lineno
            for linea in range(nodo.lineno, fin + 1):
                rangos[linea] = (nodo.lineno, fin)
        if isinstance(nodo, ast.For):
            fin = nodo.iter.end_lineno
            for linea in range(nodo.lineno, fin + 1):
                rangos[linea] = (nodo.lineno, fin)
        if isinstance(nodo, ast.ClassDef):
            for metodo in nodo.body:
                if isinstance(metodo, ast.FunctionDef):
                    for decorador in metodo.decorator_list:
                        if isinstance(decorador, ast.Name) and decorador.id == "property":
                            _PROPIEDADES.add((ruta, f"{nodo.name}.{metodo.name}"))
    _SENTENCIAS[ruta] = rangos
    return rangos


def pulir(pasos):
    """1) Cada línea se lleva a la sentencia completa (una sentencia en varias líneas = un paso).
    2) Se sacan las lecturas de @property sin nada adentro.
    3) Varios resúmenes seguidos dentro de la misma sentencia se agrupan en un paso."""
    pulidos = []
    ultima_sentencia = {}      # por función: (archivo, inicio) de la última sentencia mostrada
    funciones_con_error = set()
    for paso in pasos:
        if paso["tipo"] == "excepcion":
            if paso["error"] in ("StopIteration", "GeneratorExit"):
                continue
            funciones_con_error.add(paso["funcion"])
        if paso["tipo"] == "sale" and paso["funcion"] in funciones_con_error:
            funciones_con_error.discard(paso["funcion"])
            continue                              # no "devolvió": la excepción sigue subiendo
        if paso["tipo"] == "entra":
            ultima_sentencia.pop(paso["funcion"], None)
        if "archivo" in paso and paso["tipo"] in ("linea", "excepcion"):
            rango = _analizar(paso["archivo"]).get(paso["linea"], (paso["linea"], paso["linea"]))
            paso["desde"], paso["hasta"] = rango
            paso["linea"] = rango[0]
        if paso["tipo"] == "resumen":
            _analizar(paso["archivo"])
            if (paso["archivo"], paso["funcion"]) in _PROPIEDADES and not paso["base"] and not paso["error"]:
                continue
        anterior = pulidos[-1] if pulidos else None
        if paso["tipo"] == "linea":
            clave = (paso["archivo"], paso["linea"])
            if ultima_sentencia.get(paso["funcion"]) == clave:
                continue                          # sigue siendo la misma sentencia (varias líneas)
            ultima_sentencia[paso["funcion"]] = clave
        if paso["tipo"] == "resumen" and anterior is not None and anterior["tipo"] in ("resumen", "grupo") \
                and not paso["base"] and not paso["error"] and anterior["pila"] == paso["pila"] \
                and not anterior.get("base") and not anterior.get("error"):
            if anterior["tipo"] == "resumen":
                anterior = {"tipo": "grupo", "pila": anterior["pila"], "capa": anterior["capa"],
                            "llamadas": [anterior], "archivo": anterior["archivo"], "linea": anterior["linea"]}
                pulidos[-1] = anterior
            anterior["llamadas"].append(paso)
            continue
        pulidos.append(paso)
    return pulidos


def archivos_usados(pedidos):
    usados = set()
    for pedido in pedidos:
        for paso in pedido["pasos"]:
            if "archivo" in paso:
                usados.add(paso["archivo"])
    codigo = {}
    for ruta in sorted(usados):
        codigo[ruta] = (RAIZ / ruta).read_text().split("\n")
    return codigo


if __name__ == "__main__":
    crudo = json.loads((SALIDA / "ejecucion.json").read_text())
    pedidos = []
    for pedido in crudo:
        pasos = pulir(procesar(pedido))
        pedidos.append({k: v for k, v in pedido.items() if k != "eventos"} | {"pasos": pasos})
        print(pedido["clave"], len(pasos), "pasos")
    salida = {"pedidos": pedidos, "codigo": archivos_usados(pedidos)}
    destino = SALIDA / "pasos.json"
    destino.write_text(json.dumps(salida, ensure_ascii=False))
    print("guardado", destino, destino.stat().st_size // 1024, "KB")
