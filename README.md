# CRCE — Centro Regional de Coordinación de Emergencias

TP Integrador 2026 · Paradigmas de Programación V · FIE-UNDEF

Dominio en Python puro (solo biblioteca estándar), orientado a objetos, expuesto mediante una API REST
(FastAPI) por capas con persistencia en MongoDB.

**Ver en línea:** https://franacu.github.io/ProyectoFinal-PP5/ — recorrido del backend: las clases, sus
relaciones e interacciones, y el código real ejecutándose pedido por pedido, del JSON hasta MongoDB.

## Ver el proyecto en tu computadora (paso a paso)

Para mirar el recorrido no hace falta instalar nada: alcanza con el enlace de arriba. Para correr el
sistema hacen falta además Docker y uv (pasos 3 y 3b).

**1. Requisitos**

- Git
- Python 3.13 o superior (`python3 --version` para comprobarlo)
- [uv](https://docs.astral.sh/uv/) (opcional pero recomendado): `curl -LsSf https://astral.sh/uv/install.sh | sh`
  en macOS/Linux, o `powershell -c "irm https://astral.sh/uv/install.ps1 | iex"` en Windows

**2. Clonar el repositorio**

```bash
git clone https://github.com/franacu/ProyectoFinal-PP5.git
cd ProyectoFinal-PP5
```

**3. Instalar y comprobar que todo funciona** (debe terminar con `456 passed`)

```bash
uv sync
uv run python -m pytest -q
```

Los tests no necesitan MongoDB. Cada prueba de la API corre dos veces: con repositorios en memoria y con
los repositorios de MongoDB sobre `mongomock` (una base Mongo simulada), de modo que también se prueba
que cada objeto se guarde y se restaure sin pérdidas.

**3b. Levantar la API REST con MongoDB y Keycloak**

Todo en contenedores (MongoDB, Keycloak y la API; la API hace la carga inicial al arrancar):

```bash
docker compose up -d --build
```

Para desarrollar con recarga automática, solo la base y Keycloak en contenedores:

```bash
docker compose up -d db keycloak
uv run python -m app.semilla
uv run fastapi dev
```

La **interfaz gráfica** queda en http://localhost:8000 (redirige a `/app/`), la documentación de la API en
`/docs`, Keycloak en http://localhost:8080 y la base MongoDB en http://localhost:8081 (mongo-express, `admin` / `admin`). En la interfaz se ingresa con los usuarios de la tabla; cada perfil
ve solo sus pantallas y las operaciones rechazadas muestran el motivo (por ejemplo, `VehiculoIncompatible`).
Keycloak tarda unos 30 segundos en arrancar; hasta entonces las operaciones responden 503.

**Usuarios de demostración** (carga inicial reproducible, §9). Contraseña de todos: `crce2026`.

| Usuario | Perfil | Vínculo |
|---|---|---|
| `hospital`, `municipio` | reportante | sus propios avisos |
| `operador1` | operador | — |
| `ana`, `diego`, `gabi`, `ines` | jefe de unidad | U-rescate-1, U-rescate-2, U-ambulancia-1, U-transporte-1 |
| `recursos1` | responsable de recursos | — |
| `supervisor1` | supervisor | — |

Las cuentas y perfiles están en `keycloak/crce-realm.json` (se importan solos). Las bases y unidades
las carga `app/semilla.py`; el jefe de cada unidad es la persona cuyo id coincide con su usuario.

Pedir un token y usarlo:

```bash
TOKEN=$(curl -s -X POST http://localhost:8080/realms/crce/protocol/openid-connect/token \
  -d client_id=crce-api -d grant_type=password -d username=operador1 -d password=crce2026 \
  | python3 -c "import json,sys; print(json.load(sys.stdin)['access_token'])")
curl -H "Authorization: Bearer $TOKEN" http://localhost:8000/emergencias
```

En `/docs`, el botón **Authorize** acepta ese token.

O todo en contenedores: `docker compose up -d --build`. Para probar los endpoints, abrir la carpeta
`bruno/` con [Bruno](https://www.usebruno.com/) y elegir el entorno `local`
(o por consola: `cd bruno && npx @usebruno/cli run --env local`). La colección primero inicia sesión en
Keycloak con cada perfil y después recorre avisos, recursos, misiones y cierre, con los casos negativos
(401, 403, 409, 422), PV01, PV12 y PV18. Necesita la carga inicial y puede ejecutarse varias veces seguidas.

**4. El recorrido del backend**

`docs/index.html` abre el recorrido (`docs/recorrido/`), el mismo que se publica en GitHub Pages.
Se genera a partir del código real y de una ejecución grabada de la API:

```bash
uv run python docs/recorrido/generador/grabar.py     # ejecuta los pedidos con Keycloak y Mongo simulado
uv run python docs/recorrido/generador/procesar.py   # arma los pasos
uv run python docs/recorrido/generador/armar.py      # escribe docs/recorrido/datos.js y corre los tests
```

`grabar.py` necesita Keycloak en `localhost:8080` con el realm `crce` (`docker compose up -d keycloak`).
`armar.py` alcanza si solo cambian los textos.

**Si algo falla**

| Síntoma | Solución |
|---|---|
| `command not found: python` | Usá `python3` |
| `uv: command not found` | Reabrí la terminal tras instalar uv |
| `docker`: «request returned 500 Internal Server Error» | Docker Desktop no está abierto o todavía arranca: abrilo y esperá «Engine running» |
| La API responde 503 | Keycloak todavía está arrancando: esperá unos segundos |
| «port is already allocated» | Otro proceso usa el 8000, 8080, 8081 o 27017: `docker compose down` y volvé a levantar |

## Estructura

```
dominio/
  catalogos.py     # catálogos cerrados: situaciones, gravedad, competencias, categorías, condiciones
  errores.py       # excepciones de dominio (un motivo = una clase)
  valores.py       # Ubicacion y validaciones compartidas
  historial.py     # Registro inmutable + catálogo de operaciones (§9)
  aviso.py         # Aviso (entidad, State) + Nota, Descarte; aceptar() origina la Emergencia
  emergencia.py    # Emergencia (raíz de sus misiones, State abierta/cerrada), prioridad, cierre
  mision.py        # Mision abstracta (State de 5 estados) + Evacuacion, Rescate, AsistenciaSanitaria
  unidad.py        # Unidad: condición de servicio (State) y compromiso con una misión
  flota.py         # Flota: bases y unidades; garantiza que ningún recurso esté en dos unidades
  personal.py      # Persona y competencias
  vehiculos.py     # Vehiculo polimórfico: TransportePersonas, VehiculoRescate, Ambulancia
  equipamiento.py  # Equipo y su condición
  distribucion.py  # ¿existe un reparto de personas distintas que cubra los puestos?
  fabricas.py      # factory simple: crea el vehículo o la misión a partir de su nombre de catálogo
tests/
  test_avisos.py, test_avisos_robustez.py   # Avance 1 (R1–R6)
  test_evaluacion_avisos.py                 # PV01–PV02: aceptar / descartar
  test_recursos.py                          # PV07, PV14 y unicidad de recursos
  test_asignacion.py                        # PV06–PV10
  test_ejecucion.py                         # PV11–PV13, PV15, PV18
  test_emergencias.py                       # PV03–PV05, PV16–PV18
  test_diseno.py                            # sin isinstance/type/getattr/lambda/dataclass; solo stdlib; sin hora del sistema
  test_api_avisos.py, test_api_emergencias.py  # contrato HTTP y códigos de error
  test_api_misiones.py                      # recursos, misiones y cierre por HTTP (PV04–PV18)
  test_autorizacion.py                      # perfiles (PV12), avisos propios (PV01), token, carga inicial
  test_persistencia.py                      # esquemas versionados y repositorios Mongo
  escenarios.py                             # armado de datos de ejemplo
  comparar.py                               # compara objetos valor por sus datos
documentacion/             # enunciado, Avance 1 y primera entrega (informe y presentación)
app/                       # capa de aplicación (FastAPI + MongoDB); el dominio no la conoce
  main.py                  # crear_aplicacion(): servicios, routers y manejo de errores
  dependencies.py          # entrega a cada endpoint su servicio (Depends)
  avisos/                  # router → service → repository; esquema_mongo (documento ⇄ Aviso, versionado)
  emergencias/             # emergencias y misiones; esquema v3 (migra la v1 y la v2)
  recursos/                # bases y unidades: composición y condición
  auth/                    # Keycloak: verificación del token, Usuario y perfiles, requiere(...)
  semilla.py               # carga inicial reproducible de bases y unidades
  internal/                # conexión Mongo, reloj, esquema común, errores → HTTP
keycloak/crce-realm.json   # realm con los cinco perfiles y los usuarios de demostración
interfaz/                  # interfaz gráfica (HTML, CSS y JavaScript, sin compilación) servida en /app
bruno/                     # colección de pedidos HTTP con sus verificaciones
docker-compose.yaml        # MongoDB, Keycloak, la API y mongo-express
docs/
  index.html               # portada de GitHub Pages: abre el recorrido
  recorrido/               # el recorrido del backend (index.html + datos.js + img/)
    generador/             # graba la ejecución real de la API y arma datos.js
```

## Decisiones de diseño (resumen)

- **State** en Aviso, Mision (5 estados), Emergencia y condición de servicio de Unidad: cada estado
  decide qué admite; el objeto que lo contiene delega y nunca pregunta "¿en qué estado estás?".
- **Polimorfismo por tipo de misión y de vehículo** (doble despacho): la unidad le pregunta a la
  misión y el vehículo contesta; no hay `isinstance` en el dominio (lo vigila `test_diseno.py`).
- **Null Object** para la unidad asignada de una misión: liberar una misión pendiente es no hacer nada.
- **Falla antes de modificar**: toda operación valida todo primero; un rechazo no deja cambios ni registros.
- **Historial inmutable**: cada agregado expone sus `Registro` como tupla; un registro solo se lee (propiedades sin setters) y su detalle se entrega como copia.
- **Fechas como parámetro**: el dominio nunca llama a `datetime.now()`.

## Demostración integral (PV19) en la interfaz

1. `hospital` registra un aviso de incendio y le agrega una nota.
2. `operador1` lo acepta, crea una misión de rescate, intenta asignar la ambulancia (rechazo:
   `VehiculoIncompatible`) y asigna `U-rescate-1`.
3. `recursos1` intenta poner `U-rescate-1` en mantenimiento (rechazo: `UnidadComprometida`).
4. `ana` (jefa de `U-rescate-1`) inicia la misión, registra una novedad y la finaliza como satisfactoria.
   `diego` no la ve: es de otra unidad.
5. `supervisor1` revisa el historial y cierra la emergencia.
6. `hospital` ve su aviso aceptado y la emergencia cerrada; `municipio` no ve avisos ajenos.
