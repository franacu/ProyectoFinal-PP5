"""Junta la ejecución grabada, el código fuente y los textos en docs/recorrido/datos.js."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ast  # noqa: E402
import re  # noqa: E402
import shutil  # noqa: E402
import subprocess  # noqa: E402

from contenido import (ABSTRACTAS, ARISTAS, ARQUITECTURA, CAJAS, CLASES, ETAPAS,  # noqa: E402
                       EXPLICACION_DE_PRUEBA, FLUJO, FUNCIONANDO, GUION, LINEAS, METODOS, NOTAS,
                       RELACIONES)

from caminos import CAMINOS  # noqa: E402
from explicaciones import CONDICION, DESCRIPCION, ENCADENAN, ENTRADA_A_CAPA, ENTRADA_ARRANQUE, INTENCION, SERVICIO, VENTAJAS_SERVICIOS, FLUJO_PEDIDO, ENTRADA_ESPECIAL  # noqa: E402
from consulta import CONSULTA_APP, CONSULTA_DOMINIO, LINEAS_CONSULTA  # noqa: E402

LINEAS.update(LINEAS_CONSULTA)
RAIZ = Path(__file__).resolve().parents[3]   # la raíz del repositorio
SALIDA = Path(__file__).resolve().parent / "salida"

datos = json.loads((SALIDA / "pasos.json").read_text())
codigo = datos["codigo"]


def sentencia(paso):
    if "archivo" not in paso or paso.get("linea") is None or paso["archivo"] not in codigo:
        return ""
    lineas = codigo[paso["archivo"]]
    desde = paso.get("desde", paso["linea"])
    hasta = paso.get("hasta", paso["linea"])
    return "\n".join(lineas[desde - 1:hasta])


def funciones_del_paso(paso):
    nombres = [paso.get("funcion")]
    for llamada in paso.get("llamadas", []):
        nombres.append(llamada["funcion"])
    return nombres


sin_usar = []
por_clave = {p["clave"]: p for p in datos["pedidos"]}
for nota in NOTAS:
    pedido = por_clave[nota["pedido"]]
    encontrada = False
    for paso in pedido["pasos"]:
        if paso["tipo"] in ("sale", "base"):
            continue
        if nota["funcion"] not in funciones_del_paso(paso):
            continue
        if "contiene" in nota and nota["contiene"] not in sentencia(paso):
            continue
        if "nota" in paso:
            continue
        paso["nota"] = {"titulo": nota["titulo"], "texto": nota["texto"], "tema": nota["tema"]}
        encontrada = True
        break
    if not encontrada:
        sin_usar.append((nota["pedido"], nota["funcion"], nota.get("contiene")))

for pedido in datos["pedidos"]:
    pedido["guion"] = GUION.get(pedido["clave"], [])


# ── Ubicar en el código lo que señala cada ficha ──────────────

def rango(especificacion):
    archivo = especificacion["archivo"]
    texto = (RAIZ / archivo).read_text()
    lineas = texto.split("\n")
    if archivo not in codigo:
        codigo[archivo] = lineas
    if "texto" in especificacion:
        for numero, linea in enumerate(lineas, start=1):
            if especificacion["texto"] in linea:
                return archivo, numero, min(len(lineas), numero + especificacion.get("lineas", 1) - 1)
        raise SystemExit(f"No encontré {especificacion['texto']!r} en {archivo}")
    nombres = especificacion.get("clases", []) + especificacion.get("funciones", [])
    metodos = especificacion.get("metodos", [])
    arbol = ast.parse(texto)
    inicio, fin = None, None
    encontrados = []
    for nodo in arbol.body:
        if isinstance(nodo, (ast.ClassDef, ast.FunctionDef)) and nodo.name in nombres:
            encontrados.append(nodo)
        if isinstance(nodo, ast.ClassDef):
            for miembro in nodo.body:
                if isinstance(miembro, ast.FunctionDef) and f"{nodo.name}.{miembro.name}" in metodos:
                    encontrados.append(miembro)
    for nodo in encontrados:
        desde = nodo.decorator_list[0].lineno if nodo.decorator_list else nodo.lineno
        inicio = desde if inicio is None else min(inicio, desde)
        fin = nodo.end_lineno if fin is None else max(fin, nodo.end_lineno)
    if inicio is None:
        raise SystemExit(f"No encontré {nombres} en {archivo}")
    return archivo, inicio, fin


def ubicar_linea(archivo, desde, hasta, texto):
    """Número de la línea que contiene `texto`: primero dentro del rango marcado, después en todo el archivo.
    «A >> B» significa: la primera línea con B después de la línea con A."""
    lineas = codigo[archivo]
    if " >> " in texto:
        primero, segundo = texto.split(" >> ")
        inicio = ubicar_linea(archivo, desde, hasta, primero)
        for numero in range(inicio, len(lineas) + 1):
            if segundo in lineas[numero - 1]:
                return numero
    for numero in list(range(desde, hasta + 1)) + list(range(1, len(lineas) + 1)):
        if texto in lineas[numero - 1]:
            return numero
    raise SystemExit(f"No encontré la línea {texto!r} en {archivo}")


COMENTARIO_PROPIEDADES = "# @property:"
EXPLICACION_PROPIEDADES = ("Todas las @property de esta clase dan acceso de SOLO LECTURA a los atributos privados "
                           "(los que empiezan con _). Se leen como un atributo (aviso.estado, sin paréntesis), "
                           "pero no tienen setter: desde afuera no se puede cambiar el dato guardado. Para "
                           "cambiarlo hay que llamar a un método de la clase, que verifica las reglas.")


def ficha_de_metodo(metodo):
    """Una ficha de método clave (★: se muestra en la exposición), con su camino por capas."""
    ficha = {k: v for k, v in metodo.items() if k not in ("despues_de", "lineas")}
    ficha["metodo"] = True
    ficha["estrella"] = True
    if metodo["id"] in CAMINOS:
        secciones = [s for s in ficha["ficha"] if s[0] != "Dónde se usa"]
        secciones.insert(1, ["Dónde se usa", CAMINOS[metodo["id"]]])
        ficha["ficha"] = secciones
    return ficha


# Fichas de clase que dependen de otra (se muestran como subítem de esa clase)
SUBITEMS_DE_CLASE = {"nota", "valores-mision"}


def preparar(etapa):
    for item in etapa["items"]:
        if etapa["id"] == "clases" and item["id"] in SUBITEMS_DE_CLASE:
            item["nivel"] = 1
    for item in etapa["items"]:
        if "codigo" in item:
            archivo, desde, hasta = rango(item["codigo"])
            item["archivo"], item["desde"], item["hasta"] = archivo, desde, hasta
            del item["codigo"]
        clave = etapa["id"] + "-" + item["id"]
        if clave in LINEAS:
            item["lineas"] = [[ubicar_linea(item["archivo"], item["desde"], item["hasta"], texto), explicacion]
                              for texto, explicacion in LINEAS[clave]]
        # en las fichas de clase, la línea del comentario general de las propiedades
        if etapa["id"] == "clases" and "archivo" in item and not item.get("metodo"):
            for numero in range(item["desde"], item["hasta"] + 1):
                if codigo[item["archivo"]][numero - 1].strip().startswith(COMENTARIO_PROPIEDADES):
                    item.setdefault("lineas", []).append([numero, EXPLICACION_PROPIEDADES])
                    item["lineas"].sort()
                    break
    return etapa


def lineas_de_prueba(archivo, desde, hasta):
    """Las líneas importantes de un test: qué rechazo espera y qué verifica."""
    elegidas = []
    for numero in range(desde, hasta + 1):
        texto = codigo[archivo][numero - 1].strip()
        for comienzo, explicacion in EXPLICACION_DE_PRUEBA:
            if texto.startswith(comienzo):
                elegidas.append([numero, explicacion])
                break
    return elegidas[:5]


# ── Cierre: los 19 PV con sus pruebas ─────────────────────────

def escenarios():
    arbol = ast.parse((RAIZ / "docs/escenarios.py").read_text())
    for nodo in arbol.body:
        if isinstance(nodo, ast.Assign) and getattr(nodo.targets[0], "id", "") == "ESCENARIOS":
            for tupla in nodo.value.elts:
                valores = [e.value if isinstance(e, ast.Constant) else None for e in tupla.elts[:4]]
                yield [v.replace("`", "") if v else v for v in valores]


def pruebas_por_pv():
    por_pv = {}
    for ruta in sorted((RAIZ / "tests").glob("test_*.py")):
        texto = ruta.read_text()
        archivo = str(ruta.relative_to(RAIZ))
        seccion = None
        secciones = {}
        for numero, linea in enumerate(texto.split("\n"), start=1):
            marca = re.match(r"# ── (PV\d\d)", linea)
            if marca:
                seccion = marca.group(1)
            elif linea.startswith("# ──"):
                seccion = None
            secciones[numero] = seccion
        for nodo in ast.parse(texto).body:
            if isinstance(nodo, ast.FunctionDef) and nodo.name.startswith("test_"):
                nombre = re.match(r"test_(pv\d\d)_", nodo.name)
                pv = nombre.group(1).upper() if nombre else secciones.get(nodo.lineno)
                if pv:
                    desde = nodo.decorator_list[0].lineno if nodo.decorator_list else nodo.lineno
                    por_pv.setdefault(pv, []).append((archivo, nodo.name, desde, nodo.end_lineno))
    return por_pv


RECORRIDO_DE_PV = {"PV02": "A3", "PV04": "B1", "PV05": "B1", "PV07": "C3", "PV08": "C2", "PV10": "C3",
                   "PV11": "D4", "PV12": "D1", "PV14": "C4", "PV16": "D5", "PV18": "C1"}

resultado_pytest = subprocess.run(["uv", "run", "pytest", "-q", "-p", "no:cacheprovider"], cwd=RAIZ,
                                  capture_output=True, text=True).stdout.strip().split("\n")[-1]
print("pytest:", resultado_pytest)
por_pv = pruebas_por_pv()
items_cierre = [{"id": "resultado", "titulo": "Las pruebas", "vista": "pruebas",
                 "ficha": [["Resultado real", resultado_pytest],
                           ["Bruno", "41 pedidos HTTP contra la API levantada: todos en verde."],
                           ["Cómo leer esta etapa", "Cada PV del enunciado, con lo que pide, cómo lo resuelve el "
                                                    "modelo y las pruebas que lo verifican."]]}]
for pv, titulo, pide, resuelve in escenarios():
    pruebas = por_pv.get(pv, [])
    item = {"id": pv.lower(), "titulo": f"{pv} · {titulo}",
            "ficha": [["Qué pide", pide], ["Cómo lo resuelve", resuelve],
                      ["Pruebas", [f"{nombre}  ({archivo.split('/')[-1]})" for archivo, nombre, _, _ in pruebas]
                       or ["Se verifica en las pruebas de API y en Bruno."]]]}
    if pv in RECORRIDO_DE_PV:
        item["recorrido"] = RECORRIDO_DE_PV[pv]
    if pruebas:
        archivo, nombre, desde, hasta = pruebas[0]
        codigo.setdefault(archivo, (RAIZ / archivo).read_text().split("\n"))
        item["archivo"], item["desde"], item["hasta"] = archivo, desde, hasta
        item["lineas"] = lineas_de_prueba(archivo, desde, hasta)
    items_cierre.append(item)
items_cierre.append({"id": "pv19", "titulo": "PV19 · Demostración integral", "recorrido": "A1",
                     "ficha": [["Qué pide", "Recorrer el flujo completo: aviso, emergencia, misiones, asignación, "
                                            "ejecución, cierre e historial."],
                               ["Cómo se demuestra", "Es el recorrido de las etapas 3 a 6: 16 pedidos HTTP reales, "
                                                     "de A1 a D5, con lo que pasa adentro del backend."]]})
conteo = []
for ruta in sorted((RAIZ / "tests").glob("test_*.py")):
    cantidad = subprocess.run(["uv", "run", "pytest", "-q", "--co", "-p", "no:cacheprovider", str(ruta)], cwd=RAIZ,
                              capture_output=True, text=True).stdout.strip().split("\n")[-1].split(" ")[0]
    conteo.append([ruta.name, int(cantidad)])
items_cierre[0]["archivos"] = conteo
CIERRE = {"id": "cierre", "tipo": "fichas", "titulo": "Cierre: los 19 PV", "minutos": 1, "estacion": "dominio",
          "idea": "Cada punto de verificación del enunciado tiene pruebas que lo demuestran.", "items": items_cierre}



def en_orden(etapa):
    """Los puntos de cada ficha se recorren de arriba hacia abajo del código, sin repetir líneas."""
    for item in etapa["items"]:
        vistas, lineas = set(), []
        for numero, texto in sorted(item.get("lineas", []), key=lambda par: par[0]):
            if numero not in vistas:
                vistas.add(numero)
                lineas.append([numero, texto])
        item["lineas"] = lineas
    return etapa


# ── Interacciones: el comportamiento (los métodos), ordenado por clase ──
POR_ID = {}
for item in CLASES["items"] + CONSULTA_DOMINIO["items"]:
    POR_ID[item["id"]] = item
for metodo in METODOS:
    POR_ID[metodo["id"]] = ficha_de_metodo(metodo)
    LINEAS["interacciones-" + metodo["id"]] = metodo["lineas"]
for clave in list(LINEAS):
    if clave in ("clases-estados-aviso", "clases-estados"):
        LINEAS["interacciones-" + clave[len("clases-"):]] = LINEAS[clave]
    elif clave.startswith("consulta-dominio-"):
        nueva = "interacciones-" + clave[len("consulta-dominio-"):]
        LINEAS[nueva] = LINEAS.get(nueva, []) + LINEAS[clave]

# Fichas que se fusionan: la primera recibe las líneas de la segunda
FUSIONES = {"estados-aviso": "aviso-estados", "estados": "mision-estados", "distribucion": "distribucion-ayudante"}
for destino, origen in FUSIONES.items():
    LINEAS["interacciones-" + destino] = LINEAS.get("interacciones-" + destino, []) + LINEAS.pop("interacciones-" + origen, [])
POR_ID["estados"]["titulo"] = "Los cinco estados de la misión (State)"
POR_ID["estados"]["codigo"] = {"archivo": "dominio/mision.py", "texto": "class _Estado(ABC):", "lineas": 100}
POR_ID["aviso-validar"]["titulo"] = "Registrar: el constructor valida (_validar_datos)"

ORDEN_INTERACCIONES = [
    ("Aviso", ["aviso-validar", "aviso-agregar-nota", "aviso-descartar", "aviso-aceptar", "estados-aviso",
               "aviso-restaurar"]),
    ("Emergencia", ["emergencia-crear-mision", "emergencia-asignar", "emergencia-operador", "emergencia-jefe",
                    "emergencia-cerrar", "emergencia-estados", "emergencia-prioridad", "emergencia-restaurar"]),
    ("Misión", ["mision-tipos", "mision-verificaciones", "mision-asignar", "mision-finalizar", "mision-operaciones",
                "estados", "mision-null", "mision-emergencia", "vista-mision", "mision-restaurar"]),
    ("Unidad", ["unidad-comprometer", "distribucion", "unidad-retirar", "unidad-personal-vehiculo",
                "unidad-equipamiento", "unidad-condicion", "unidad-servicio", "unidad-restaurar"]),
    ("Flota", ["flota-incorporar", "flota-altas", "flota-unicidad", "flota-consulta"]),
    ("Vehículo y equipo", ["vehiculo-base", "vehiculo-categorias", "equipo"]),
    ("Valores, catálogos y fábricas", ["valores", "catalogos", "fabricas", "registro-dato"]),
]
items_interacciones = []
for grupo, ids in ORDEN_INTERACCIONES:
    for id_ in ids:
        item = dict(POR_ID[id_])
        item["grupo"], item["nivel"] = grupo, 1
        item["etiqueta"] = item["titulo"].split(" · ")[-1]
        item.pop("estacion", None)
        items_interacciones.append(item)
INTERACCIONES = {
    "id": "interacciones", "tipo": "fichas", "titulo": "Las interacciones", "minutos": 5, "estacion": "dominio",
    "idea": "El comportamiento: qué se pueden pedir los objetos entre sí, método por método. ★ = se muestra en la exposición.",
    "items": items_interacciones,
}
CLASES["items"] = [x for x in CLASES["items"] if x["id"] not in ("estados-aviso", "estados", "distribucion")]
CLASES["minutos"] = 4
CLASES["idea"] = "La estructura: qué es cada clase, qué atributos guarda y por qué son privados."

# ── Arquitectura: cada capa con sus archivos como subítems ──
APP = {x["id"]: x for x in CONSULTA_APP["items"]}
for clave, lineas in list(LINEAS.items()):
    if clave.startswith("consulta-app-"):
        LINEAS["arquitectura-" + clave[len("consulta-app-"):]] = lineas
ORDEN_ARQUITECTURA = [
    ("capas", None, ["armado", "inyeccion", "reloj"]),
    (None, "Router y DTO (el JSON)", ["router-avisos", "router-emergencias", "router-recursos", "dto-comunes",
                                       "dto-avisos", "dto-emergencias", "dto-recursos"]),
    (None, "Servicios (casos de uso)", ["servicio-avisos", "servicio-emergencias-consultas",
                                        "servicio-emergencias-operaciones", "servicio-recursos"]),
    ("seguridad", None, ["seguridad-usuario", "seguridad-keycloak"]),
    ("repositorio", None, ["repos-avisos", "repos-avisos-mongo", "repos-emergencias", "repos-emergencias-mongo",
                           "repos-flota", "repos-flota-mongo", "reloj-conexion"]),
    ("documento", None, ["esquema-comun", "esquema-avisos", "esquema-emergencias", "esquema-recursos"]),
    ("errores-http", None, ["errores-manejadores"]),
    ("swagger", None, []),
    ("docker", None, ["semilla"]),
]
ORIGINAL = {x["id"]: x for x in ARQUITECTURA["items"]}
nuevos = []
for padre, grupo, hijos in ORDEN_ARQUITECTURA:
    if padre:
        nuevos.append(ORIGINAL[padre])
    for id_ in hijos:
        item = dict(APP[id_])
        item["nivel"] = 1
        item["etiqueta"] = item["titulo"]
        item.pop("grupo", None)
        if grupo:
            item["grupo"] = grupo
        nuevos.append(item)
ARQUITECTURA["items"] = nuevos


for etapa in ETAPAS:
    etapa["tipo"] = "reproductor"
todas = ([preparar(CLASES), preparar(RELACIONES), en_orden(preparar(INTERACCIONES))] + ETAPAS +
         [preparar(ARQUITECTURA), CIERRE, FUNCIONANDO])

# imágenes que usan las fichas: se copian junto a la página
destino_imagenes = RAIZ / "docs/recorrido/img"
destino_imagenes.mkdir(parents=True, exist_ok=True)
for origen in ("sistema/kc-roles.webp", "docs/docs-rutas.webp", "docs/docs-authorized.webp", "docker/desktop.webp"):
    shutil.copy(RAIZ / "docs/img" / origen, destino_imagenes / origen.split("/")[-1])

diagrama = {"cajas": CAJAS, "abstractas": ABSTRACTAS, "aristas": ARISTAS}
for etapa in ETAPAS:
    etapa["encadenan"] = ENCADENAN[etapa["id"]]
for pedido in datos["pedidos"]:
    pedido["intencion"] = INTENCION[pedido["clave"]]
    pedido["flujo"] = FLUJO_PEDIDO[pedido["clave"]]
salida = {"condicion": CONDICION, "descripcion": DESCRIPCION, "entrada_a_capa": ENTRADA_A_CAPA, "entrada_arranque": ENTRADA_ARRANQUE, "servicio": SERVICIO, "entrada_especial": ENTRADA_ESPECIAL, "ventajas_servicios": VENTAJAS_SERVICIOS, "etapas": todas, "pedidos": datos["pedidos"], "codigo": codigo, "flujo": FLUJO, "diagrama": diagrama}
destino = RAIZ / "docs/recorrido/datos.js"
destino.parent.mkdir(parents=True, exist_ok=True)
destino.write_text("window.RECORRIDO = " + json.dumps(salida, ensure_ascii=False) + ";\n")
print("notas sin enganchar:", sin_usar)
print("guardado", destino, destino.stat().st_size // 1024, "KB")

# Número de versión en los enlaces: así el navegador no usa una copia vieja guardada en caché.
import hashlib  # noqa: E402

pagina = RAIZ / "docs/recorrido/index.html"
version = hashlib.sha256(destino.read_bytes() + pagina.read_bytes()).hexdigest()[:8]
pagina.write_text(re.sub(r'datos\.js\?v=\w+', f"datos.js?v={version}", pagina.read_text()))
portada = RAIZ / "docs/index.html"
portada.write_text(re.sub(r'recorrido/\?v=\w+', f"recorrido/?v={version}", portada.read_text()))
print("versión de los enlaces:", version)
