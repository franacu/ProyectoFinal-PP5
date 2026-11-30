"""Textos del recorrido: etapas, guion de cada pedido y notas sobre pasos concretos.

Cada nota se engancha al PRIMER paso del pedido que cumple:
- misma función (o, en un paso agrupado, alguna de sus llamadas), y
- si se indica `contiene`, la sentencia de ese paso contiene ese texto;
- si se indica `base`, es una operación de Mongo sobre ese documento.
"""

ETAPAS = [
    {
        "id": "arranque",
        "titulo": "El servidor arranca",
        "minutos": 2,
        "idea": "Antes del primer pedido: se arma la aplicación, se conecta a MongoDB y se crean los servicios.",
        "pedidos": ["S0"],
    },
    {
        "id": "aviso",
        "titulo": "De aviso a emergencia",
        "minutos": 6,
        "idea": "Seguimos un incendio real desde que llega el JSON hasta que queda guardado en Mongo.",
        "pedidos": ["A1", "A2", "A3", "A4"],
    },
    {
        "id": "mision",
        "titulo": "De emergencia a misión",
        "minutos": 5,
        "idea": "El texto \"rescate\" del JSON se convierte en un objeto Rescate sin un solo if.",
        "pedidos": ["B1", "B2"],
    },
    {
        "id": "asignacion",
        "titulo": "El operador asigna la unidad",
        "minutos": 8,
        "idea": "Tres intentos reales: dos rechazos y una reserva. Después, la unidad comprometida no se toca.",
        "pedidos": ["C0", "C1", "C2", "C3", "C4"],
    },
    {
        "id": "ejecucion",
        "titulo": "El jefe ejecuta y el supervisor cierra",
        "minutos": 5,
        "idea": "Autorización de dos niveles, la unidad que se libera y el cierre por polimorfismo.",
        "pedidos": ["D1", "D2", "D3", "D4", "D5"],
    },
]

GUION = {
    "S0": ["Todavía no hay pedidos: se ejecuta uvicorn app.main:app.",
           "Se arma la aplicación: rutas y manejadores de errores.",
           "lifespan conecta a Mongo y crea los tres servicios, UNA vez.",
           "Quedan en app.state: de ahí los saca cada pedido."],
    "A1": ["Entra un POST con el token de Keycloak del hospital.",
           "Antes del router corre la seguridad: token válido y perfil reportante.",
           "El aviso nace pendiente y se guarda en la colección avisos."],
    "A2": ["Cada pedido vuelve a leer de Mongo: el aviso se reconstruye con su estado.",
           "El estado decide si admite notas: le preguntamos y no hay if."],
    "A3": ["Es el pedido clave: el aviso origina la emergencia.",
           "Orden: calcular el estado siguiente, crear la emergencia, recién después cambiar el aviso.",
           "Al final se escriben dos colecciones."],
    "A4": ["El mismo pedido otra vez. Ahora el estado es _Aceptado.",
           "La excepción sube capa por capa hasta el manejador, que responde 409.",
           "La base no se toca."],
    "B1": ["De texto a clase: la fábrica busca la clase en un diccionario.",
           "La misión nace pendiente y sin unidad (Null Object).",
           "Queda dentro de la emergencia: composición, también en el documento de Mongo."],
    "B2": ["Evacuación pide la cantidad de personas: Evacuacion redefine crear().",
           "Falta el dato, el constructor lanza y nunca existe una misión a medias: 422."],
    "C0": ["El responsable de recursos pone en mantenimiento U-rescate-2.",
           "La condición de servicio también es un State."],
    "C1": ["Primer intento: unidad en mantenimiento.",
           "Falla el paso 1 de comprometer(): la misión sigue pendiente."],
    "C2": ["Segundo intento: una ambulancia para un rescate.",
           "Doble despacho: decide el tipo de misión y después el tipo de vehículo."],
    "C3": ["Tercer intento: la unidad correcta pasa los 7 pasos.",
           "La línea 7 de comprometer() es donde la unidad queda reservada.",
           "Mongo: U-rescate-1 ahora guarda mision_comprometida_id."],
    "C4": ["¿Carla pertenece a U-rescate-1? Sí, está en su diccionario _personal.",
           "Pero la unidad está comprometida: no se modifica (409)."],
    "D1": ["Diego es jefe, pasa la seguridad por perfil.",
           "Pero no es el jefe de ESTA unidad: lo rechaza el dominio con 403."],
    "D2": ["Ana sí es la jefa: la misión pasa a en ejecución."],
    "D3": ["Las novedades solo se admiten en ejecución: lo decide el estado."],
    "D4": ["Finalizar valida el resultado y recién después libera la unidad."],
    "D5": ["Cerrar pregunta a cada misión: ¿concluiste?, ¿fuiste exitosa?",
           "Cada estado responde a su manera: polimorfismo."],
}

NOTAS = [
    # ── A2/A4: el aviso vuelve de Mongo ──
    {"pedido": "A2", "funcion": "RepositorioAvisosMongo.obtener", "contiene": "find_one",
     "titulo": "Cada pedido vuelve a leer",
     "texto": "Entre un pedido y otro el aviso no queda en memoria: vive en Mongo. Por eso primero se lee el "
              "documento con find_one.",
     "tema": "Persistencia"},
    {"pedido": "A2", "funcion": "Aviso.restaurar", "contiene": "_CLASE_DE_ESTADO[estado]()",
     "titulo": "El texto vuelve a ser un estado",
     "texto": "En Mongo el estado es el texto «pendiente». Con el diccionario _CLASE_DE_ESTADO vuelve a ser un "
              "objeto _Pendiente, sin un solo if (factory simple).",
     "tema": "State · factory simple"},
    {"pedido": "A2", "funcion": "Aviso.restaurar", "contiene": "aviso = cls(",
     "titulo": "Se reconstruye con el constructor",
     "texto": "restaurar() llama al constructor normal (valida los datos de nuevo) y después le pone el estado, "
              "las notas y el historial guardados.",
     "tema": "Validar al construir"},
    {"pedido": "A4", "funcion": "Aviso.restaurar", "contiene": "_CLASE_DE_ESTADO[estado]()",
     "titulo": "Ahora vuelve como _Aceptado",
     "texto": "El documento dice «aceptado»: el objeto que se arma tiene el estado _Aceptado. Por eso, cuando "
              "se le pida aceptar, va a rechazar.",
     "tema": "State"},
    # ── S0: arranque ──
    {"pedido": "S0", "funcion": "crear_aplicacion", "contiene": "FastAPI(", "titulo": "Nace la aplicación",
     "texto": "uvicorn importa app/main.py y se ejecuta su última línea: app = crear_aplicacion(). Acá se crea el "
              "objeto FastAPI. Todavía no hay base de datos ni servicios.",
     "tema": "Arquitectura en capas"},
    {"pedido": "S0", "funcion": "Router.__init__", "contiene": "self.registrar", "titulo": "Cada ruta, a su método",
     "texto": "add_api_route une POST /avisos con el método registrar() de este router. Por eso, cuando llegue A1, "
              "FastAPI ya sabe a qué método llamar.",
     "tema": "Router (FastAPI)"},
    {"pedido": "S0", "funcion": "registrar_manejadores", "contiene": "ErrorDeDominio",
     "titulo": "Los errores, también al arrancar",
     "texto": "Se registra qué función responde cada excepción del dominio: 422 por defecto; 404, 403 y 409 para "
              "las más específicas. Durante los pedidos nadie hace try/except.",
     "tema": "Manejo de errores"},
    {"pedido": "S0", "funcion": "crear_aplicacion.<locals>.lifespan", "contiene": "conexion.conectar",
     "titulo": "lifespan: lo que corre UNA vez",
     "texto": "Antes de aceptar el primer pedido, FastAPI ejecuta lifespan(). Recién acá se conecta a MongoDB.",
     "tema": "Ciclo de vida de la aplicación"},
    {"pedido": "S0", "funcion": "ConexionMongo.conectar", "contiene": "ping",
     "titulo": "¿Mongo responde?",
     "texto": "ping comprueba que la base esté en línea. Si no responde, el servidor no arranca: mejor fallar acá "
              "que en el primer pedido.",
     "tema": "Persistencia"},
    {"pedido": "S0", "funcion": "crear_aplicacion.<locals>._instalar_servicios", "contiene": "servicio_avisos",
     "titulo": "Acá nace app.state.servicio_avisos",
     "texto": "Se crea el ServicioAvisos con sus repositorios y el reloj, y se guarda en app.state. Es el mismo "
              "objeto que después devuelve servicio_de_avisos() en cada pedido.",
     "tema": "Inyección de dependencias"},
    {"pedido": "S0", "funcion": "ServicioAvisos.__init__", "contiene": "self._avisos",
     "titulo": "El servicio recibe sus herramientas",
     "texto": "Inyección por constructor: el servicio recibe el repositorio, pero no sabe si es de Mongo o en "
              "memoria (así lo prueban los tests).",
     "tema": "Inyección de dependencias"},
    {"pedido": "S0", "funcion": "crear_aplicacion.<locals>.lifespan", "contiene": "yield",
     "titulo": "Servidor listo",
     "texto": "En el yield el servidor queda esperando pedidos. Al apagarlo, sigue después del yield y cierra la "
              "conexión a Mongo.",
     "tema": "Ciclo de vida de la aplicación"},
    # ── A1 ──
    {"pedido": "A1", "funcion": "usuario_actual", "titulo": "La seguridad corre antes que el router",
     "texto": "FastAPI resuelve primero las dependencias (Depends). usuario_actual verifica la firma del "
              "token contra Keycloak y arma el Usuario. Sin token: 401. Con otro perfil: 403.",
     "tema": "Inyección de dependencias · autenticación (clase 12)"},
    {"pedido": "A1", "funcion": "requiere.<locals>.verificar", "contiene": "tiene_alguno_de",
     "titulo": "Primer nivel de autorización: el perfil",
     "texto": "requiere(Perfil.REPORTANTE) deja pasar solo a ese perfil. El segundo nivel (¿es SU aviso?, "
              "¿es SU unidad?) lo decide el dominio.",
     "tema": "Roles y permisos explícitos (clase 12, diap. 13)"},
    {"pedido": "A1", "funcion": "Router.registrar", "contiene": "servicio.registrar",
     "titulo": "Router fino: traduce y delega",
     "texto": "El JSON ya llegó validado por Pydantic (AvisoCrear). El router convierte los DTO a objetos "
              "del dominio y llama al servicio. El reportante sale del token, no del cuerpo.",
     "tema": "DTO en el borde, dominio rico (clase 9, diap. 5 y 9)"},
    {"pedido": "A1", "funcion": "Aviso.__init__", "contiene": "_validar_datos",
     "titulo": "Validar antes de existir",
     "texto": "Si falta un dato o está fuera de catálogo se lanza DatoDeAvisoInvalido y el objeto nunca "
              "existe a medias.",
     "tema": "Invariantes en el constructor (clase 3, diap. 11)"},
    {"pedido": "A1", "funcion": "Aviso.__init__", "contiene": "_Pendiente()",
     "titulo": "El aviso guarda un objeto estado",
     "texto": "No guarda un texto \"pendiente\": guarda una instancia de _Pendiente. Desde ahora, lo que "
              "dependa del estado se le pregunta a ese objeto.",
     "tema": "State (clase 5, diap. 11–14)"},
    {"pedido": "A1", "funcion": "Aviso.__init__", "contiene": "self._notas",
     "titulo": "Encapsulamiento",
     "texto": "La lista es privada (_notas). Afuera, la propiedad notas devuelve una tupla: no tiene append, "
              "así que la única forma de agregar es agregar_nota(), donde viven las reglas.",
     "tema": "Colecciones internas protegidas (clase 3, diap. 13–14)"},
    {"pedido": "A1", "funcion": "RepositorioAvisosMongo.guardar", "contiene": "replace_one",
     "titulo": "Del objeto al documento",
     "texto": "a_documento() convierte el Aviso en un diccionario con su versión de esquema. replace_one con "
              "upsert: como el _id no existía, lo crea.",
     "tema": "Repository y conversión explícita (clase 10, diap. 10 y 14)"},
    # ── A2 ──
    {"pedido": "A2", "funcion": "ServicioAvisos.obtener", "titulo": "Cada pedido lee de la base",
     "texto": "find_one trae el documento y desde_documento() llama a Aviso.restaurar(), que reconstruye el "
              "objeto con su estado guardado. La API no guarda nada en memoria entre pedidos.",
     "tema": "Repository (clase 10)"},
    {"pedido": "A2", "funcion": "_Pendiente.permitir_nota", "titulo": "Polimorfismo por estado",
     "texto": "Corre la versión de _Pendiente: no hace nada, la nota se admite. Si el aviso estuviera aceptado "
              "correría _Aceptado.permitir_nota, que lanza AvisoNoPendiente.",
     "tema": "State: el contexto delega (clase 5, diap. 16)"},
    {"pedido": "A2", "funcion": "Aviso.agregar_nota", "contiene": "self._notas.append",
     "titulo": "Recién acá cambia el objeto",
     "texto": "Antes se verificó el estado, el autor, la nota y el registro. Si algo fallaba, el aviso quedaba "
              "exactamente como estaba.",
     "tema": "Validar antes de modificar (clase 3, diap. 11)"},
    # ── A3 ──
    {"pedido": "A3", "funcion": "Aviso.aceptar", "contiene": "self._estado.aceptar()",
     "titulo": "Paso 1: preguntarle al estado",
     "texto": "El estado devuelve el estado siguiente, pero todavía no se asigna: si lo que sigue falla, el "
              "aviso sigue pendiente.",
     "tema": "State · validar antes de modificar"},
    {"pedido": "A3", "funcion": "_Pendiente.aceptar", "titulo": "La transición la decide el estado",
     "texto": "_Pendiente.aceptar() devuelve _Aceptado(). Ningún if pregunta \"¿estás pendiente?\".",
     "tema": "State (clase 5, diap. 17)"},
    {"pedido": "A3", "funcion": "Aviso.aceptar", "contiene": "Emergencia(",
     "titulo": "Paso 2: el aviso crea la emergencia",
     "texto": "Le pasa sus datos (ubicación, reportante) y los confirmados por el operador (tipo y gravedad). "
              "El aviso no guarda la emergencia: la crea y la devuelve. Es una dependencia, no una asociación.",
     "tema": "Dependencia vs. asociación (clase 2, diap. 23)"},
    {"pedido": "A3", "funcion": "Emergencia.__init__", "contiene": "_Abierta()",
     "titulo": "La emergencia también es State",
     "texto": "Nace abierta. Mientras esté abierta, admite misiones; cerrada, todo lanza EmergenciaCerrada.",
     "tema": "State (clase 5)"},
    {"pedido": "A3", "funcion": "Aviso.aceptar", "contiene": "self._estado = estado_siguiente",
     "titulo": "Paso 3: recién ahora cambia el aviso",
     "texto": "Todo lo que podía fallar ya pasó. Por eso un aviso origina una sola emergencia: el próximo "
              "intento encuentra el estado _Aceptado.",
     "tema": "Cardinalidad aviso 1 → 0..1 emergencia, garantizada por el estado"},
    {"pedido": "A3", "funcion": "RepositorioEmergenciasMongo.guardar", "contiene": "replace_one",
     "titulo": "Dos colecciones",
     "texto": "Se escribe la emergencia (documento nuevo, versión 3) y después se actualiza el aviso (estado "
              "aceptado y un registro más en su historial).",
     "tema": "Service coordina, repository persiste (clase 10, diap. 11)"},
    # ── A4 ──
    {"pedido": "A4", "funcion": "_Aceptado.aceptar", "titulo": "El mismo mensaje, otra respuesta",
     "texto": "Ahora el estado guardado es _Aceptado. Su aceptar() lanza AvisoNoPendiente.",
     "tema": "Polimorfismo sin isinstance (clase 3, diap. 42–43)"},
    {"pedido": "A4", "funcion": "ServicioAvisos.aceptar", "contiene": "aviso.aceptar",
     "titulo": "La excepción sube por las capas",
     "texto": "Nadie la atrapa: ni el servicio ni el router. Como no se llegó a guardar(), la base no cambió.",
     "tema": "Excepciones de dominio (clase 3, diap. 16–17)"},
    {"pedido": "A4", "funcion": "_conflicto", "titulo": "Del error del dominio al código HTTP",
     "texto": "AvisoNoPendiente está en ERRORES_DE_CONFLICTO: responde 409. El dominio no conoce HTTP; la "
              "traducción está centralizada en errores_http.py.",
     "tema": "Mapeo de errores a HTTP (clase 11)"},
    # ── B1 ──
    {"pedido": "B1", "funcion": "crear_mision", "contiene": "CLASE_DE_MISION[tipo]",
     "titulo": "Factory simple",
     "texto": "Un diccionario traduce TipoMision.RESCATE a la clase Rescate. Agregar un tipo es una clase y "
              "una línea más en el diccionario.",
     "tema": "Factory simple (clase 5, diap. 40)"},
    {"pedido": "B1", "funcion": "Mision.crear", "titulo": "Default redefinible",
     "texto": "Rescate no redefine crear(): corre el de la base, que ignora la cantidad de personas.",
     "tema": "Herencia: método con default redefinible (clase 3, diap. 35)"},
    {"pedido": "B1", "funcion": "Mision.__init__", "contiene": "_SinUnidad()",
     "titulo": "Null Object",
     "texto": "La misión nace sin unidad, pero con un objeto que se comporta como una: liberar() no hace nada "
              "y exigir_jefe() rechaza. Así no hay if unidad is None.",
     "tema": "Null Object"},
    {"pedido": "B1", "funcion": "Mision.verificar_situacion",
     "titulo": "La base arma el flujo, la hija pone el dato",
     "texto": "verificar_situacion() está escrita una sola vez en Mision, pero usa situaciones_admitidas, "
              "que define cada subclase. Una evacuación en un accidente vial se rechaza acá (PV05).",
     "tema": "Herencia: la base arma el flujo (clase 3, diap. 36)"},
    {"pedido": "B1", "funcion": "Emergencia.crear_mision", "contiene": "self._misiones[mision.id]",
     "titulo": "Composición",
     "texto": "La misión queda dentro de la emergencia. Afuera solo salen VistaMision (fotos de solo lectura): "
              "para operar una misión hay que pasar por la emergencia. Emergencia 1 → 0..* misiones.",
     "tema": "Composición (clase 2, diap. 18)"},
    {"pedido": "B1", "funcion": "RepositorioEmergenciasMongo.guardar", "contiene": "replace_one",
     "titulo": "En Mongo también es composición",
     "texto": "La misión no tiene colección propia: va embebida en el documento de la emergencia.",
     "tema": "Diseño del documento"},
    # ── B2 ──
    {"pedido": "B2", "funcion": "Evacuacion.crear", "titulo": "Evacuacion redefine crear()",
     "texto": "Es la única que necesita la cantidad de personas, así que es la única que la pasa. La fábrica "
              "no pregunta qué tipo es.",
     "tema": "Herencia: redefinición (clase 3, diap. 35)"},
    {"pedido": "B2", "funcion": "Evacuacion.__init__", "contiene": "es_entero_positivo",
     "titulo": "Extensión del constructor",
     "texto": "Valida su dato propio y recién después llama a super().__init__(). Sin la cantidad, la misión "
              "nunca se crea.",
     "tema": "super() (clase 3, diap. 26)"},
    {"pedido": "B2", "funcion": "_dato_invalido", "titulo": "422: datos que violan una regla",
     "texto": "MisionInvalida no es conflicto ni prohibido: cae en el manejador general de ErrorDeDominio.",
     "tema": "Jerarquía de excepciones (clase 3, diap. 17)"},
    # ── C0 ──
    {"pedido": "C0", "funcion": "Unidad.cambiar_condicion_de_servicio", "contiene": "_CLASE_DE_CONDICION",
     "titulo": "Otra factory simple",
     "texto": "\"en_mantenimiento\" se traduce a la clase _EnMantenimiento con un diccionario.",
     "tema": "Factory simple"},
    {"pedido": "C0", "funcion": "Unidad._cambiar_condicion", "contiene": "_exigir_modificable",
     "titulo": "¿Se puede modificar?",
     "texto": "Todas las operaciones administrativas empiezan por _exigir_modificable(): una unidad con misión "
              "no se toca.",
     "tema": "Regla §8.4"},
    # ── C1 ──
    {"pedido": "C1", "funcion": "Mision.asignar", "contiene": "self._estado.asignar()",
     "titulo": "Estado siguiente calculado, no asignado",
     "texto": "_Pendiente devuelve _Asignada(), pero se guarda en una variable local. Si comprometer() falla, "
              "la misión sigue pendiente.",
     "tema": "Validar antes de modificar (PV18)"},
    {"pedido": "C1", "funcion": "Unidad.comprometer", "titulo": "Las 7 verificaciones de §8.2",
     "texto": "La unidad sabe qué tiene (condición, vehículo, personal, equipo). La misión sabe qué pide. "
              "comprometer() las cruza en orden y reserva solo si pasan todas.",
     "tema": "Responsabilidades (clase 2, CRC)"},
    {"pedido": "C1", "funcion": "_EnMantenimiento.verificar_habilitada", "titulo": "State de la unidad",
     "texto": "En mantenimiento, verificar_habilitada() lanza UnidadNoHabilitada. Habilitada, no hace nada.",
     "tema": "State (clase 5)"},
    {"pedido": "C1", "funcion": "_conflicto", "titulo": "Nada cambió",
     "texto": "La excepción salió antes de _guardar(): la misión sigue pendiente, la unidad libre, la base "
              "intacta. Respuesta 409.",
     "tema": "PV18: una operación rechazada no deja cambios"},
    # ── C2 ──
    {"pedido": "C2", "funcion": "Rescate.verificar_vehiculo", "titulo": "Doble despacho: primer salto",
     "texto": "La unidad llama a mision.verificar_vehiculo(vehiculo). Como la misión es un Rescate, corre "
              "Rescate.verificar_vehiculo, que le pide al vehículo verificar_rescate().",
     "tema": "Polimorfismo por el tipo de misión"},
    {"pedido": "C2", "funcion": "Vehiculo.verificar_rescate", "titulo": "Doble despacho: segundo salto",
     "texto": "El vehículo es una Ambulancia, que NO redefine verificar_rescate(): corre el default de la base "
              "Vehiculo, que rechaza. Nadie comparó categorías con if.",
     "tema": "Herencia: default redefinible (clase 3, diap. 35)"},
    # ── C3 ──
    {"pedido": "C3", "funcion": "VehiculoRescate.verificar_rescate", "titulo": "Este sí lo redefine",
     "texto": "VehiculoRescate redefine verificar_rescate() con pass: sirve para rescatar.",
     "tema": "Herencia: redefinición"},
    {"pedido": "C3", "funcion": "Mision.verificar_personal", "titulo": "Personas distintas por puesto",
     "texto": "Rescate pide conducción, rescate, rescate. existe_distribucion() prueba repartos: Bruno conduce, "
              "Ana y Carla rescatan. Nadie cubre dos puestos.",
     "tema": "PV07"},
    {"pedido": "C3", "funcion": "Unidad.comprometer", "contiene": "self._mision_id = mision.id",
     "titulo": "Esta es la línea de la asignación",
     "texto": "Paso 7: pasaron todas las verificaciones y recién ahora la unidad queda reservada para la misión.",
     "tema": "La línea que se pregunta en la defensa"},
    {"pedido": "C3", "funcion": "Mision.asignar", "contiene": "_ConUnidad(unidad)",
     "titulo": "De Null Object a la unidad real",
     "texto": "La misión cambia _SinUnidad por _ConUnidad. Desde ahora liberar() y exigir_jefe() delegan en "
              "la unidad. Misión 0..* → 0..1 unidad: asociación.",
     "tema": "Asociación (clase 2, diap. 23)"},
    {"pedido": "C3", "funcion": "RepositorioEmergenciasMongo.guardar", "contiene": "replace_one",
     "titulo": "Lo que quedó en la base",
     "texto": "La unidad U-rescate-1 guarda mision_comprometida_id. La misión, dentro de la emergencia, guarda "
              "estado asignada y unidad_id.",
     "tema": "Repository"},
    # ── C4 ──
    {"pedido": "C4", "funcion": "Unidad.retirar_personal",
     "titulo": "¿Cómo sé si una persona pertenece a una unidad?",
     "texto": "La unidad guarda su personal en un diccionario por id: tiene_persona(id) es preguntar por la "
              "clave. Y la Flota recorre todas las unidades para que nadie esté en dos (_exigir_persona_libre).",
     "tema": "Agregación: la persona existe fuera de la unidad (clase 2, diap. 17)"},
    {"pedido": "C4", "funcion": "Unidad._exigir_modificable", "titulo": "Comprometida: no se modifica",
     "texto": "La unidad tiene misión: cualquier cambio administrativo se rechaza antes de tocar nada.",
     "tema": "Regla §8.4"},
    # ── D ──
    {"pedido": "D1", "funcion": "Unidad.exigir_jefe", "contiene": "self._jefe_id",
     "titulo": "Segundo nivel de autorización",
     "texto": "Diego pasó requiere(Perfil.JEFE_UNIDAD), pero no es el jefe de esta unidad. Lo decide el "
              "dominio: NoEsJefeDeLaUnidad → 403.",
     "tema": "Cuanto más fuerte el dominio, menos casos de borde en la API"},
    {"pedido": "D2", "funcion": "_Asignada.iniciar", "titulo": "Asignada → en ejecución",
     "texto": "Otra transición decidida por el estado.", "tema": "State"},
    {"pedido": "D3", "funcion": "_EnEjecucion.permitir_novedad", "titulo": "Solo en ejecución",
     "texto": "En cualquier otro estado, permitir_novedad() hereda el rechazo por defecto de la base _Estado.",
     "tema": "Herencia: default de la base"},
    {"pedido": "D4", "funcion": "Mision.finalizar", "contiene": "Resultado(",
     "titulo": "Primero el resultado, después liberar",
     "texto": "Si faltaran las tareas, Resultado lanza y la unidad no se libera.", "tema": "PV18"},
    {"pedido": "D4", "funcion": "Unidad.liberar", "contiene": "self._mision_id = None",
     "titulo": "La unidad vuelve a estar disponible",
     "texto": "La misión delegó en _ConUnidad, que delegó en la unidad.", "tema": "Delegación"},
    {"pedido": "D5", "funcion": "_Abierta.cerrar", "contiene": "verificar_concluida",
     "titulo": "Cerrar le pregunta a cada misión",
     "texto": "¿Concluiste? _Finalizada y _Cancelada no hacen nada; _Pendiente, _Asignada y _EnEjecucion "
              "lanzan MisionSinConcluir.",
     "tema": "Polimorfismo entre estados (clase 5)"},
    {"pedido": "D5", "funcion": "_Finalizada.es_exitosa", "titulo": "¿Fuiste exitosa?",
     "texto": "Solo _Finalizada puede contestar que sí, y solo con resultado satisfactorio. Las demás heredan "
              "el False de la base.",
     "tema": "Herencia: default de la base"},
    {"pedido": "D5", "funcion": "_Abierta.cerrar", "contiene": "_Cerrada()", "titulo": "Emergencia cerrada",
     "texto": "Desde ahora, cualquier operación sobre sus misiones lanza EmergenciaCerrada.", "tema": "State"},
]


# ══ Etapas de fichas (sin reproductor) ══════════════════════════
# Cada ítem muestra en el centro el código real (o imágenes), y a la derecha su ficha.
# `codigo`: {"archivo", y una de: "clases": [...], "funciones": [...], "texto": "...", "lineas": n}

FLUJO = [
    ("Reportante", "registra un aviso", "Aviso"),
    ("Operador", "lo acepta: nace la emergencia", "Emergencia"),
    ("Operador", "crea misiones y asigna unidades", "Misión → Unidad"),
    ("Jefe de unidad", "inicia, informa y finaliza", "Misión"),
    ("Supervisor", "cierra la emergencia", "Emergencia"),
]

CLASES = {
    "id": "clases", "tipo": "fichas", "titulo": "Las clases", "minutos": 9, "estacion": "dominio",
    "idea": "Qué pide el informe, en una línea, cómo quedó cada clase y sus métodos clave, línea por línea.",
    "items": [
        {"id": "sistema", "titulo": "El sistema en una pantalla", "vista": "flujo",
         "ficha": [
             ["Qué pide el informe", "Un Centro Regional de Coordinación de Emergencias: recibe avisos, los "
              "convierte en emergencias, las atiende con misiones que ejecutan unidades y deja un historial "
              "que no se puede alterar."],
             ["Cinco perfiles", ["Reportante", "Operador", "Responsable de recursos", "Jefe de unidad", "Supervisor"]],
             ["Cómo está organizado el código", ["dominio/: las reglas, Python puro, sin FastAPI ni Mongo",
                                                 "app/: la API (router, servicio, repositorio, seguridad)",
                                                 "tests/: 456 pruebas"]],
         ]},
        {"id": "aviso", "titulo": "Aviso", "codigo": {"archivo": "dominio/aviso.py", "clases": ["Aviso"]},
         "ficha": [
             ["Qué pide el informe", "§2.1 y §7.1: el reportante registra un aviso (ubicación, tipo, gravedad "
              "estimada, descripción). Pendiente admite notas; el operador lo acepta o lo descarta con justificación."],
             ["Tipo", "Entidad: tiene identidad (id) y cambia de estado."],
             ["Atributos (privados)", ["_id, _reportante_id, _ubicacion", "_tipo, _gravedad_estimada, _descripcion",
                                       "_estado: un objeto _Pendiente / _Aceptado / _Descartado",
                                       "_notas, _descarte, _registros"]],
             ["Métodos", ["agregar_nota()", "descartar()", "aceptar() → Emergencia", "restaurar() (desde la base)"]],
             ["Tema", "Encapsulamiento: solo @property de lectura, colecciones como tuple."],
         ]},
        {"id": "estados-aviso", "titulo": "Estados del aviso (EstadoAviso)",
         "codigo": {"archivo": "dominio/aviso.py", "texto": "class EstadoAviso(Enum):", "lineas": 90},
         "ficha": [
             ["Para qué está EstadoAviso", "Es la lista cerrada de NOMBRES de los estados: pendiente, aceptado, "
                                           "descartado. Es lo que ve el mundo de afuera: viaja en el JSON "
                                           "(\"estado\": \"pendiente\"), se guarda en Mongo y se usa para filtrar "
                                           "(GET /avisos?estado=pendiente). Solo es un nombre: no tiene comportamiento."],
             ["Y las clases _Pendiente, _Aceptado, _Descartado", "Son los estados de verdad (patrón State): cada "
                                           "una decide qué se puede hacer con el aviso en ese momento. Son privadas "
                                           "(guion bajo): solo el aviso las usa. Cada una lleva su nombre público en "
                                           "el atributo `nombre`."],
             ["Tres piezas con nombre parecido (ninguna se confunde con otra)", [
                 "Aviso.descartar() → el MÉTODO: es el único que DESCARTA, la acción.",
                 "Descarte → los DATOS del descarte: quién, por qué y cuándo. Como un acta: no hace nada, se guarda.",
                 "_Descartado → el ESTADO en que queda el aviso: decide qué se puede hacer después (nada: todo lanza error).",
                 "EstadoAviso.DESCARTADO → el NOMBRE de ese estado, el que viaja en el JSON y se guarda en Mongo.",
             ]],
             ["Cómo se combinan al descartar", [
                 "1. aviso.descartar() le pregunta al estado actual: _Pendiente devuelve _Descartado().",
                 "2. Crea el Descarte con la justificación (si está vacía, Descarte lanza).",
                 "3. Guarda el Descarte y cambia _estado a _Descartado.",
                 "4. Desde afuera, aviso.estado devuelve EstadoAviso.DESCARTADO.",
             ]],
             ["Tema", "State (clase 5, diap. 11–17): el aviso no pregunta «¿estoy pendiente?»; le delega al objeto estado."],
         ]},
        {"id": "nota", "titulo": "Nota y Descarte",
         "codigo": {"archivo": "dominio/aviso.py", "clases": ["Nota", "Descarte"]},
         "ficha": [
             ["Qué pide el informe", "R2: notas del reportante mientras el aviso está pendiente. R4: descartar "
              "exige justificación."],
             ["Tipo", "Objetos valor: se validan en __init__ y después no cambian (propiedades sin setter)."],
             ["Por qué", "Si la nota no tiene texto, Nota(...) lanza y nunca existe una nota inválida."],
             ["¿Descarte descarta?", "No. Descarte no tiene ningún método que descarte: es solo el registro de "
                                     "los datos del descarte (quién, por qué, cuándo), validados al crearse. El que "
                                     "descarta es el método Aviso.descartar(), que crea un Descarte y lo guarda."],
             ["Tema", "Invariantes en el constructor (clase 3, diap. 11)."],
         ]},
        {"id": "emergencia", "titulo": "Emergencia",
         "codigo": {"archivo": "dominio/emergencia.py", "clases": ["Emergencia"]},
         "ficha": [
             ["Qué pide el informe", "§7.2 y §4: nace al aceptar un aviso con tipo y gravedad confirmados; se "
              "atiende con misiones; se lista por prioridad; el supervisor la cierra."],
             ["Tipo", "Entidad y raíz de agregado: toda operación sobre una misión pasa por ella."],
             ["Atributos", ["_aviso_id, _reportante_id, _ubicacion, _tipo, _gravedad, _creada_en",
                            "_estado: _Abierta / _Cerrada", "_misiones: dict id → Mision", "_registros"]],
             ["Métodos", ["crear_mision, asignar_mision, reasignar_mision, cancelar_mision",
                          "rechazar_mision, iniciar_mision, registrar_novedad, finalizar_mision", "cerrar()"]],
             ["Tema", "Composición: las misiones salen como VistaMision, de solo lectura."],
         ]},
        {"id": "mision", "titulo": "Misión y sus tres tipos",
         "codigo": {"archivo": "dominio/mision.py", "clases": ["Mision", "Evacuacion", "Rescate", "AsistenciaSanitaria"]},
         "ficha": [
             ["Qué pide el informe", "§6: evacuación (cantidad de personas, transporte, conducción + evacuación), "
              "rescate (vehículo de rescate, conducción + 2 rescate, equipo de rescate) y asistencia sanitaria "
              "(ambulancia, conducción + primeros auxilios, equipo sanitario)."],
             ["Tipo", "Mision es abstracta (ABC). Cada subclase define sus datos de clase: tipo, "
                      "situaciones_admitidas, puestos."],
             ["Lo que la base resuelve una vez", ["verificar_situacion()", "verificar_personal()",
                                                  "asignar, iniciar, finalizar… (delegan en el estado)"]],
             ["Lo que cada hija define", ["verificar_vehiculo() (abstracto)", "verificar_equipamiento() (abstracto)",
                                          "Evacuacion: crear() y cantidad_personas"]],
             ["Tema", "Herencia con clase abstracta y default redefinible (clase 3, diap. 32–37)."],
         ]},
        {"id": "valores-mision", "titulo": "Novedad, Resultado y VistaMision",
         "codigo": {"archivo": "dominio/mision.py", "clases": ["Novedad", "Resultado", "VistaMision"]},
         "ficha": [
             ["Qué pide el informe", "§2.3: el jefe registra novedades y, al finalizar, el resultado y las tareas."],
             ["Tipo", "Objetos valor. VistaMision es la foto de solo lectura que sale de la emergencia."],
             ["Tema", "Encapsulamiento: afuera nadie puede llamar a mision.cancelar()."],
         ]},
        {"id": "unidad", "titulo": "Unidad", "codigo": {"archivo": "dominio/unidad.py", "clases": ["Unidad"]},
         "ficha": [
             ["Qué pide el informe", "§5.2 y §8: tiene asiento en una base, un jefe, personal, un vehículo y "
              "equipamiento; una misión a la vez; comprometida no se modifica; condición de servicio."],
             ["Atributos", ["_base_id, _jefe_id", "_personal: dict id → Persona (el jefe incluido)",
                            "_vehiculo, _equipamiento: dict id → Equipo",
                            "_condicion: _Habilitada / _EnMantenimiento / _FueraDeServicio",
                            "_mision_id: la misión que la compromete o None"]],
             ["Métodos clave", ["comprometer(mision): las 7 verificaciones", "liberar(), exigir_jefe()",
                                "tiene_persona(id): ¿pertenece?", "incorporar_/retirar_ personal y equipo"]],
             ["Tema", "Responsabilidades: la unidad sabe qué tiene; la misión, qué pide."],
         ]},
        {"id": "recursos", "titulo": "Persona y Equipo",
         "codigo": {"archivo": "dominio/personal.py", "clases": ["Persona"]},
         "ficha": [
             ["Qué pide el informe", "§5.3: cada persona tiene una o varias competencias. §5.5: equipos de "
              "rescate y sanitarios, operativos o no."],
             ["Tipo", "Objetos valor. Equipo.con_condicion() devuelve un equipo nuevo: el original no cambia."],
             ["Tema", "Validación en __init__; colecciones como tuple."],
         ]},
        {"id": "vehiculos", "titulo": "Vehículo y sus tres categorías",
         "codigo": {"archivo": "dominio/vehiculos.py", "clases": ["Vehiculo", "TransportePersonas", "VehiculoRescate", "Ambulancia"]},
         "ficha": [
             ["Qué pide el informe", "§5.4: transporte de personas (con capacidad de evacuados), vehículo de "
              "rescate y ambulancia."],
             ["La idea", "Por defecto un vehículo NO sirve para ninguna misión: la base rechaza "
                         "verificar_evacuacion/rescate/asistencia y cada categoría redefine solo la suya."],
             ["Extensión con super()", "TransportePersonas valida su capacidad y llama a super().__init__()."],
             ["Tema", "Herencia: default redefinible (clase 3, diap. 35) y polimorfismo sin isinstance."],
         ]},
        {"id": "flota", "titulo": "Flota y BaseOperativa",
         "codigo": {"archivo": "dominio/flota.py", "clases": ["BaseOperativa", "Flota"]},
         "ficha": [
             ["Qué pide el informe", "§5.1 y §5.2: bases operativas con unidades; una persona, un vehículo o un "
              "equipo no pueden estar en dos unidades."],
             ["Por qué existe Flota", "La unicidad entre unidades no la puede controlar una sola unidad: la Flota "
                                      "ve todas y la verifica antes de incorporar."],
             ["Tema", "Asignar la responsabilidad a quien tiene la información (CRC, clase 2)."],
         ]},
        {"id": "registro", "titulo": "Registro (historial)",
         "codigo": {"archivo": "dominio/historial.py", "clases": ["Registro"]},
         "ficha": [
             ["Qué pide el informe", "§9: cada operación deja quién, cuándo, qué y sobre qué recursos; el "
              "historial no se modifica."],
             ["Cómo", "Objeto valor sin setters; las entidades exponen registros como tuple."],
         ]},
        {"id": "estados", "titulo": "Los estados también son clases",
         "codigo": {"archivo": "dominio/mision.py", "clases": ["_Estado", "_Pendiente", "_Asignada", "_EnEjecucion", "_Finalizada", "_Cancelada"]},
         "ficha": [
             ["Qué pide el informe", "§8.1: pendiente, asignada, en ejecución, finalizada, cancelada, con "
              "transiciones permitidas."],
             ["Cómo", "La base _Estado rechaza todo por defecto. Cada estado redefine solo lo que admite y "
                      "devuelve el estado siguiente."],
             ["Dónde más", ["Aviso: _Pendiente, _Aceptado, _Descartado", "Emergencia: _Abierta, _Cerrada",
                            "Unidad: _Habilitada, _EnMantenimiento, _FueraDeServicio"]],
             ["Tema", "State (clase 5, diap. 11–17)."],
         ]},
        {"id": "errores", "titulo": "Las excepciones del dominio",
         "codigo": {"archivo": "dominio/errores.py", "texto": "class ErrorDeDominio", "lineas": 122},
         "ficha": [
             ["Qué pide el informe", "Rechazar con un motivo cada operación inválida."],
             ["Cómo", "Todas heredan de ErrorDeDominio y agrupan por familia: AsignacionRechazada reúne "
                      "UnidadNoHabilitada, VehiculoIncompatible, PersonalInsuficiente…"],
             ["Herencia múltiple", "UnidadOcupada es AsignacionRechazada y UnidadComprometida a la vez."],
             ["Tema", "Herencia que solo agrega significado (clase 3, diap. 16–17)."],
         ]},
    ],
}

# Diagrama de relaciones: cajas (x, y, ancho) y aristas.
CAJAS = {
    "Nota": (30, 20, 130), "Descarte": (30, 130, 130), "Aviso": (250, 75, 150), "Emergencia": (490, 75, 150),
    "Mision": (730, 75, 150), "Novedad": (950, 20, 130), "Resultado": (950, 130, 130),
    "Evacuacion": (555, 200, 135), "Rescate": (700, 200, 100), "AsistenciaSanitaria": (835, 200, 185),
    "Registro": (250, 230, 150), "Flota": (250, 400, 150), "BaseOperativa": (450, 470, 160),
    "Unidad": (730, 330, 150), "Persona": (950, 290, 130), "Equipo": (950, 380, 130),
    "Vehiculo": (730, 460, 150), "TransportePersonas": (540, 560, 180), "VehiculoRescate": (735, 560, 160),
    "Ambulancia": (910, 560, 140),
}
ABSTRACTAS = ["Mision", "Vehiculo"]

RELACIONES = {
    "id": "relaciones", "tipo": "fichas", "titulo": "Las relaciones", "minutos": 4, "estacion": "dominio",
    "idea": "Cada flecha del diagrama es una línea de código.",
    "items": [
        {"id": "todo", "titulo": "El diagrama completo", "vista": "diagrama", "aristas": "todas",
         "ficha": [["Cómo leerlo", ["◆ composición: la parte vive dentro del todo",
                                    "◇ agregación: la parte existe por su cuenta",
                                    "→ asociación: se conocen", "⇢ dependencia: la usa o la crea, no la guarda",
                                    "△ herencia"]],
                   ["Qué NO muestra", "Para que entre en pantalla, cada caja tiene solo el nombre de la clase. "
                                      "Sus atributos y métodos están en la etapa «Clases» (una ficha por clase) y en la "
                                      "Consulta. En cada relación de acá se explica qué atributo y qué método la implementan."],
                   ["Criterio de la cátedra", "Clase 2, diap. 17–23."]]},
        {"id": "r-notas", "titulo": "Aviso ◆ Nota, Descarte", "vista": "diagrama", "aristas": ["aviso-nota", "aviso-descarte"],
         "codigo": {"archivo": "dominio/aviso.py", "texto": "self._notas = []", "lineas": 2},
         "ficha": [["Tipo", "Composición: la nota no existe fuera de su aviso."],
                   ["Cardinalidad", ["Aviso 1 → 0..* Nota", "Aviso 1 → 0..1 Descarte"]],
                   ["En el código", "Listas privadas; la nota se crea adentro de agregar_nota()."]]},
        {"id": "r-crea", "titulo": "Aviso ⇢ Emergencia", "vista": "diagrama", "aristas": ["aviso-emergencia"],
         "codigo": {"archivo": "dominio/aviso.py", "texto": "emergencia = Emergencia(self._id", "lineas": 2},
         "ficha": [["Tipo", "Dependencia: aceptar() crea la emergencia y la devuelve; el aviso no la guarda. "
                            "La emergencia sí recuerda su aviso (aviso_id)."],
                   ["Cardinalidad", "Aviso 1 → 0..1 Emergencia. La garantiza el estado: aceptado no se acepta otra vez."],
                   ["Se ve en", "Recorrido A3 y A4."]]},
        {"id": "r-misiones", "titulo": "Emergencia ◆ Misión", "vista": "diagrama", "aristas": ["emergencia-mision"],
         "codigo": {"archivo": "dominio/emergencia.py", "texto": "self._misiones = {}", "lineas": 1},
         "ficha": [["Tipo", "Composición: la misión vive dentro de la emergencia y se guarda embebida en su documento."],
                   ["Cardinalidad", "Emergencia 1 → 0..* Misión"],
                   ["En el código", "dict privado por id; afuera sale una tupla de VistaMision."]]},
        {"id": "r-novedades", "titulo": "Misión ◆ Novedad, Resultado", "vista": "diagrama",
         "aristas": ["mision-novedad", "mision-resultado"],
         "codigo": {"archivo": "dominio/mision.py", "texto": "self._novedades = []", "lineas": 2},
         "ficha": [["Tipo", "Composición."], ["Cardinalidad", ["Misión 1 → 0..* Novedad", "Misión 1 → 0..1 Resultado"]]]},
        {"id": "r-herencia-mision", "titulo": "Misión △ Evacuación, Rescate, Asistencia", "vista": "diagrama",
         "aristas": ["h-evacuacion", "h-rescate", "h-asistencia"],
         "codigo": {"archivo": "dominio/mision.py", "clases": ["Evacuacion", "Rescate", "AsistenciaSanitaria"]},
         "ficha": [["Tipo", "Herencia de una clase abstracta (Mision). No se puede crear una «Mision» a secas."],
                   ["Qué hereda cada una", "Los métodos del flujo: asignar(), reasignar(), cancelar(), rechazar(), "
                                           "iniciar(), registrar_novedad(), finalizar(). Y las verificaciones comunes: "
                                           "verificar_personal(), verificar_situacion(), _exigir_equipo()."],
                   ["Qué pone cada una", ["Atributos de clase: tipo, situaciones_admitidas, puestos",
                                          "Método verificar_vehiculo(): a qué método del vehículo llama",
                                          "Método verificar_equipamiento(): qué equipo pide"]],
                   ["Por qué son distintas", ["Evacuación: transporte con capacidad suficiente; sin equipo",
                                              "Rescate: vehículo de rescate, equipo de rescate, conductor + 2 rescatistas",
                                              "Asistencia sanitaria: ambulancia, equipo sanitario, conductor + primeros auxilios"]]]},
        {"id": "r-unidad", "titulo": "Misión → Unidad", "vista": "diagrama", "aristas": ["mision-unidad"],
         "codigo": {"archivo": "dominio/mision.py", "clases": ["_SinUnidad", "_ConUnidad"]},
         "ficha": [["Tipo", "Asociación: la misión conoce a su unidad mientras la tiene; la unidad recuerda la "
                            "misión que la compromete (_mision_id)."],
                   ["Cardinalidad", ["Misión 0..* → 0..1 Unidad", "Unidad → 0..1 misión activa a la vez"]],
                   ["Null Object", "Sin unidad, _SinUnidad; con unidad, _ConUnidad. Nunca None."],
                   ["Se ve en", "Recorrido C3."]]},
        {"id": "r-flota", "titulo": "Flota ◆ Base, Unidad", "vista": "diagrama",
         "aristas": ["flota-base", "flota-unidad", "base-unidad"],
         "codigo": {"archivo": "dominio/flota.py", "texto": "self._bases = {}", "lineas": 2},
         "ficha": [["Tipo", ["Flota ◆ BaseOperativa y Flota ◆ Unidad: composición",
                            "BaseOperativa → Unidad: asociación (la unidad guarda base_id)"]],
                   ["Cardinalidad", ["Base 1 → 0..* Unidad", "Unidad → exactamente 1 base"]]]},
        {"id": "r-personal", "titulo": "Unidad ◇ Persona, Vehículo, Equipo", "vista": "diagrama",
         "aristas": ["unidad-persona", "unidad-vehiculo", "unidad-equipo"],
         "codigo": {"archivo": "dominio/unidad.py", "texto": "personal_por_id = {}", "lineas": 12},
         "ficha": [["Tipo", "Agregación: la persona, el vehículo y el equipo existen por su cuenta; se "
                            "incorporan, se retiran o se cambian."],
                   ["Cardinalidad", ["Unidad 1 → 1..* Persona (1 jefe)", "Unidad 1 → 1 Vehículo",
                                     "Unidad 1 → 0..* Equipo", "Persona → 0..1 Unidad (lo controla la Flota)"]],
                   ["¿Pertenece?", "tiene_persona(id): pregunta si el id es clave de _personal."]]},
        {"id": "r-herencia-vehiculo", "titulo": "Vehículo △ tres categorías", "vista": "diagrama",
         "aristas": ["h-transporte", "h-vrescate", "h-ambulancia"],
         "codigo": {"archivo": "dominio/vehiculos.py", "clases": ["Vehiculo", "TransportePersonas", "VehiculoRescate", "Ambulancia"]},
         "ficha": [["Tipo", "Herencia con default redefinible: la base Vehiculo tiene un MÉTODO por cada tipo de "
                            "misión y todos rechazan; cada hija redefine solo el que habilita."],
                   ["Los tres métodos", ["verificar_evacuacion(cantidad): lo llama Evacuacion → solo TransportePersonas sirve (si entran)",
                                         "verificar_rescate(): lo llama Rescate → solo VehiculoRescate sirve",
                                         "verificar_asistencia(): lo llama AsistenciaSanitaria → solo Ambulancia sirve"]],
                   ["Cómo se llega", ["unidad.comprometer(mision) llama al método mision.verificar_vehiculo(vehiculo)",
                                      "Rescate.verificar_vehiculo() llama al método vehiculo.verificar_rescate()",
                                      "Python ejecuta la versión de la clase REAL del vehículo: si es VehiculoRescate, pass (sirve); "
                                      "si es Ambulancia, la de la base (lanza)"]],
                   ["Por qué así", "Nadie pregunta «¿qué categoría sos?» con if: la misión pide lo suyo y el vehículo "
                                   "contesta. Es doble despacho (dos llamadas polimórficas seguidas)."],
                   ["Se ve en", "Recorrido C2 (ambulancia a un rescate: rechazada) y C3 (vehículo de rescate: aceptado)."]]},
        {"id": "r-historial", "titulo": "Aviso, Emergencia, Unidad ◆ Registro", "vista": "diagrama",
         "aristas": ["aviso-registro", "emergencia-registro", "unidad-registro"],
         "codigo": {"archivo": "dominio/aviso.py", "texto": "self._registros = [primer_registro]", "lineas": 1},
         "ficha": [["Tipo", "Composición: cada entidad lleva su historial."],
                   ["Cardinalidad", "1 → 1..* Registro (nace con el primero)."]]},
    ],
}

ARISTAS = [
    # id, desde, hasta, tipo, cardinalidad en "desde", cardinalidad en "hasta"
    ("aviso-nota", "Aviso", "Nota", "composicion", "1", "0..*"),
    ("aviso-descarte", "Aviso", "Descarte", "composicion", "1", "0..1"),
    ("aviso-emergencia", "Aviso", "Emergencia", "dependencia", "1", "0..1"),
    ("emergencia-mision", "Emergencia", "Mision", "composicion", "1", "0..*"),
    ("mision-novedad", "Mision", "Novedad", "composicion", "1", "0..*"),
    ("mision-resultado", "Mision", "Resultado", "composicion", "1", "0..1"),
    ("h-evacuacion", "Evacuacion", "Mision", "herencia", "", ""),
    ("h-rescate", "Rescate", "Mision", "herencia", "", ""),
    ("h-asistencia", "AsistenciaSanitaria", "Mision", "herencia", "", ""),
    ("mision-unidad", "Mision", "Unidad", "asociacion", "0..*", "0..1", 13),
    ("aviso-registro", "Aviso", "Registro", "composicion", "1", "1..*"),
    ("emergencia-registro", "Emergencia", "Registro", "composicion", "", ""),
    ("unidad-registro", "Unidad", "Registro", "composicion", "", ""),
    ("flota-unidad", "Flota", "Unidad", "composicion", "1", "0..*"),
    ("flota-base", "Flota", "BaseOperativa", "composicion", "1", "0..*"),
    ("base-unidad", "BaseOperativa", "Unidad", "asociacion", "1", "0..*"),
    ("unidad-persona", "Unidad", "Persona", "agregacion", "1", "1..*"),
    ("unidad-equipo", "Unidad", "Equipo", "agregacion", "1", "0..*"),
    ("unidad-vehiculo", "Unidad", "Vehiculo", "agregacion", "1", "1"),
    ("h-transporte", "TransportePersonas", "Vehiculo", "herencia", "", ""),
    ("h-vrescate", "VehiculoRescate", "Vehiculo", "herencia", "", ""),
    ("h-ambulancia", "Ambulancia", "Vehiculo", "herencia", "", ""),
]

ARQUITECTURA = {
    "id": "arquitectura", "tipo": "fichas", "titulo": "Arquitectura y persistencia", "minutos": 4,
    "idea": "Lo que no se ve: cómo se arma la aplicación, cómo se guarda y quién puede entrar.",
    "items": [
        {"id": "capas", "titulo": "Las capas y hacia dónde apuntan", "estacion": "router",
         "codigo": {"archivo": "app/main.py", "funciones": ["crear_aplicacion"]},
         "ficha": [["Regla", "router → servicio → dominio. El dominio no importa nada de app/ (lo verifica "
                             "test_diseno.py)."],
                   ["Dónde se arma", "crear_aplicacion() crea los servicios una sola vez con sus repositorios: "
                                     "en los tests, en memoria; en producción, MongoDB."],
                   ["Tema", "Arquitectura por capas (clase 10, diap. 6–8)."]]},
        {"id": "repositorio", "titulo": "Repository: un contrato, dos implementaciones", "estacion": "repositorio",
         "codigo": {"archivo": "app/emergencias/repository.py", "texto": "class RepositorioEmergencias(Protocol):", "lineas": 30},
         "ficha": [["Qué es", "Protocol define qué métodos tiene que tener un repositorio. El servicio depende de "
                              "ese contrato, no de Mongo."],
                   ["Implementaciones", ["En memoria: para los tests", "MongoDB: mongo_repository.py"]],
                   ["Tema", "Repository (clase 10, diap. 10)."]]},
        {"id": "documento", "titulo": "El documento y sus versiones", "estacion": "mongo",
         "codigo": {"archivo": "app/emergencias/esquema_mongo.py", "texto": "VERSION_ESQUEMA = 3", "lineas": 22},
         "ficha": [["Qué guarda Mongo", "Cada documento lleva su número de versión. Al leer, migrar() aplica una "
                                        "por una las funciones que lo llevan a la versión actual."],
                   ["Historia", ["v1: emergencia sin misiones", "v2: agrega misiones",
                                 "v3: la cantidad de personas con campo propio"]],
                   ["Por qué", "El dominio cambia sin romper los datos ya guardados. Hay un test por migración."]]},
        {"id": "seguridad", "titulo": "Keycloak: quién es y qué puede", "estacion": "seguridad",
         "codigo": {"archivo": "app/auth/dependencies.py", "funciones": ["usuario_actual", "requiere"]},
         "imagenes": ["img/kc-roles.webp"],
         "ficha": [["Primer nivel", "usuario_actual() verifica el token contra Keycloak; requiere(Perfil.X) "
                                    "controla el perfil en cada ruta."],
                   ["Segundo nivel", "Lo decide el dominio: ¿es su aviso?, ¿es el jefe de esa unidad? (recorrido D1)."],
                   ["Tema", "Autenticación y autorización (clase 12)."]]},
        {"id": "errores-http", "titulo": "Del error del dominio al código HTTP", "estacion": "router",
         "codigo": {"archivo": "app/internal/errores_http.py", "texto": "ERRORES_PROHIBIDO = (", "lineas": 70},
         "ficha": [["Cómo", "Cuatro manejadores: 404, 403, 409 y 422. FastAPI elige el más específico."],
                   ["Por qué", "El dominio no conoce HTTP. Los routers no tienen try/except."],
                   ["Tema", "Mapeo centralizado de errores (clase 11)."]]},
        {"id": "swagger", "titulo": "Swagger: /docs", "estacion": "cliente",
         "imagenes": ["img/docs-rutas.webp", "img/docs-authorized.webp"],
         "ficha": [["Qué es", "FastAPI genera la documentación de todas las rutas con sus esquemas Pydantic; "
                              "con Authorize se prueban con un token real."]]},
        {"id": "docker", "titulo": "Docker: todo con un comando", "estacion": "cliente",
         "codigo": {"archivo": "docker-compose.yaml", "texto": "services:", "lineas": 80},
         "imagenes": ["img/desktop.webp"],
         "ficha": [["Qué levanta", "docker compose up: la API, MongoDB, Keycloak con el realm importado y mongo-express para mirar la base desde el navegador."]]},
    ],
}


# ══ Línea por línea ════════════════════════════════════════════
# Por cada ficha: (texto que identifica la línea, qué dice y por qué está así).
# Se busca primero dentro del rango marcado de la ficha y, si no está, en todo el archivo.

LINEAS = {
    # ── Clases ──
    "clases-aviso": [
        ("_validar_datos(reportante_id", "Se llama al método privado _validar_datos(), que verifica que lo que se cargó sea lo que el sistema pide (reportante, ubicación, tipo y gravedad del catálogo, descripción). Si algo falta, lanza DatoDeAvisoInvalido y el aviso nunca llega a crearse."),
        ("aviso_id = str(uuid.uuid4())", "Si no viene un id, se genera uno con uuid.uuid4(): una función de Python que devuelve un código al azar de 36 caracteres, en la práctica imposible de repetir. Es lo mismo que hace la cátedra en su repositorio (rama 04-dominio: str(uuid.uuid4())). Al traer el aviso desde la base, se le pasa el id guardado y no se genera otro."),
        ("self._estado = _Pendiente()", "Se crea el atributo privado _estado con un objeto _Pendiente (R1: todo aviso nace pendiente). Se guarda un objeto y no un texto, para después preguntarle al estado qué operaciones permite."),
        ("self._notas = []", "Se crea el atributo privado _notas, una lista vacía, porque un aviso puede tener muchas notas (0..*). Solo el método agregar_nota() la modifica."),
        ("self._descarte = None", "Se crea el atributo _descarte en None: un aviso tiene a lo sumo un descarte (0..1): o hay uno, o nada. Se completa recién cuando se llama a descartar()."),
        ("self._registros = [primer_registro]", "Se crea el historial con su primer registro, «aviso registrado» (§9)."),
        ("def notas(self):", "Se declara la propiedad notas, que devuelve una tupla. Una tupla no tiene append: desde afuera nadie puede agregar una nota salteándose las reglas."),
    ],
    "clases-estados-aviso": [
        ("class EstadoAviso(Enum):", "Se declara EstadoAviso como Enum: una lista cerrada de nombres. No hay otros estados posibles."),
        ("PENDIENTE = \"pendiente\"", "Cada valor es el texto que viaja en el JSON y se guarda en Mongo: \"pendiente\", \"aceptado\", \"descartado\"."),
        ("class _Estado(ABC):", "La base abstracta del patrón State: define las preguntas que el aviso le hace a su estado (¿admitís una nota?, ¿se puede descartar?, ¿aceptar?)."),
        ("nombre: EstadoAviso", "Cada estado lleva su nombre público. Por eso la propiedad aviso.estado devuelve el nombre y no el objeto."),
        ("class _Pendiente >> def descartar", "En pendiente, descartar() devuelve el estado siguiente: _Descartado(). No descarta nada: solo dice a qué estado se pasa. El que descarta es Aviso.descartar()."),
        ("class _Descartado(_Estado):", "_Descartado es el estado en que queda el aviso DESPUÉS de descartarlo."),
        ("raise AvisoNoPendiente(\"Un aviso descartado no puede evaluarse\")", "Si se intenta descartar o aceptar otra vez, lanza AvisoNoPendiente (409)."),
        ("class _Descartado >> def validar_descarte", "Al leer el aviso desde la base: un aviso descartado tiene que tener guardado su Descarte."),
        ("_CLASE_DE_ESTADO = {", "Traduce el nombre guardado en Mongo (EstadoAviso) a la clase del estado. Lo usa Aviso.restaurar()."),
    ],
    "clases-nota": [
        ("raise NotaInvalida(\"La nota no puede estar vacía\")", "El constructor valida el texto: si viene vacío, lanza NotaInvalida y la nota nunca se crea."),
        ("self._texto = texto", "Se guardan los datos en atributos privados, una sola vez."),
        ("def texto(self):", "Se declara una propiedad de solo lectura, sin setter: la nota no se puede cambiar después de creada. Eso es un objeto valor."),
        ("raise JustificacionVacia(\"Descartar exige una justificación\")", "R4: si no hay justificación, el constructor de Descarte lanza JustificacionVacia. Así es imposible descartar sin justificar."),
    ],
    "clases-emergencia": [
        ("raise AceptacionInvalida(\"La emergencia necesita aviso de origen", "El constructor valida los datos que le pasa el aviso antes de crear la emergencia."),
        ("self._aviso_id = aviso_id", "Se guarda el id del aviso del que nació, para saber siempre su origen. El aviso, en cambio, no guarda la emergencia."),
        ("self._gravedad = gravedad", "Se guarda la gravedad CONFIRMADA por el operador, no la estimada por el reportante."),
        ("self._estado = _Abierta()", "Se crea el estado con un objeto _Abierta. Cuando esté cerrada, todas las operaciones lanzan EmergenciaCerrada."),
        ("self._misiones = {}", "Se crea un diccionario privado de misiones con el id como clave: buscar una misión es preguntar por su clave."),
        ("def misiones(self):", "La propiedad misiones devuelve fotos de solo lectura (VistaMision), nunca las misiones: para operar una misión hay que pasar por la emergencia."),
        ("def clave_de_prioridad(self)", "Se declara la propiedad que se usa para ordenar: primero la gravedad (alta antes) y, a igual gravedad, la más antigua (§4, PV03)."),
    ],
    "clases-mision": [
        ("class Mision(ABC):", "Se declara Mision como clase abstracta (hereda de ABC): no existe una misión a secas, siempre es una Evacuacion, un Rescate o una AsistenciaSanitaria."),
        ("situaciones_admitidas: tuple", "Se declara el atributo de clase situaciones_admitidas, que cada subclase completa. La base lo usa en verificar_situacion()."),
        ("puestos: tuple", "Se declara el atributo de clase puestos: cada puesto lo cubre una persona distinta. Rescate pide conducción, rescate, rescate."),
        ("def crear(cls, objetivo: str, cantidad_personas: int | None, mision_id: str | None = None):", "Se declara el método de clase crear(), que fabrica la misión ignorando la cantidad de personas. Solo Evacuacion lo redefine porque la necesita."),
        ("def cantidad_personas(self):", "Se declara la propiedad cantidad_personas en la base, que devuelve None. Evacuacion la redefine. Así nadie tiene que preguntar «¿es una evacuación?» (clase 3, diap. 40)."),
        ("def verificar_vehiculo(self, vehiculo: Vehiculo):", "Se declara un método abstracto: cada tipo de misión lo implementa llamando a un método del vehículo (doble despacho)."),
        ("if situacion not in self.situaciones_admitidas:", "La base escribe la verificación una sola vez y usa el dato que pone cada hija (clase 3, diap. 36)."),
        ("super().__init__(objetivo, mision_id)", "Evacuacion valida su cantidad de personas y después llama al constructor de la base con super().__init__()."),
    ],
    "clases-valores-mision": [
        ("raise MisionInvalida(\"La novedad necesita autor, texto y fecha\")", "Igual que en Nota: el constructor valida y, si falta algo, lanza la excepción."),
        ("raise ResultadoInvalido(\"Finalizar exige describir las tareas realizadas\")", "§2.3: si no se describen las tareas, el constructor de Resultado lanza la excepción y la misión no se finaliza."),
        ("def satisfactorio(self):", "Se declara la propiedad satisfactorio, que se usa para cerrar la emergencia: hace falta al menos una misión satisfactoria."),
        ("class VistaMision:", "Se declara VistaMision, una foto de solo lectura: tiene los datos de la misión pero ninguna operación."),
    ],
    "clases-unidad": [
        ("dotacion = [jefe]", "Se arma la dotación empezando por el jefe: el jefe también es parte del personal."),
        ("if persona.id in personal_por_id:", "Si el mismo id aparece dos veces, se lanza RecursoDuplicado: una persona no puede figurar dos veces en la unidad."),
        ("self._personal = personal_por_id", "Se guarda el personal en un diccionario id → Persona: preguntar si alguien pertenece es preguntar por la clave."),
        ("self._condicion = _Habilitada()", "Se crea la condición de servicio con un objeto _Habilitada. Es otro uso del patrón State."),
        ("self._mision_id = None", "Se crea el atributo _mision_id en None: la unidad está libre. Cuando se comprometa, guarda el id de su única misión."),
        ("def tiene_persona(self, persona_id: str):", "Se declara el método tiene_persona(), que responde «¿esta persona pertenece a la unidad?» buscando el id en el diccionario."),
        ("self._mision_id = mision.id", "Paso 7 de comprometer(): se guarda el id de la misión. Recién acá la unidad queda reservada, después de pasar todas las verificaciones."),
        ("def _exigir_modificable(self):", "Se declara un método privado que lanza UnidadComprometida si la unidad tiene misión. Lo llaman todas las operaciones administrativas (§8.4)."),
    ],
    "clases-recursos": [
        ("competencias = tuple(competencias)", "Se convierten las competencias a tupla: así se aceptan como lista o tupla y después nadie las puede modificar."),
        ("if len(competencias) == 0:", "§5.3: si la persona no tiene competencias, se lanza RecursoInvalido."),
        ("if not Competencia.contiene(competencia):", "Se llama a Competencia.contiene() para verificar que cada competencia sea del catálogo del enunciado."),
        ("return competencia in self._competencias", "El método tiene() responde si la persona tiene esa competencia. Lo usa la distribución de puestos de una misión."),
    ],
    "clases-vehiculos": [
        ("categoria: CategoriaVehiculo  # cada subclase pone la suya", "Se declara el atributo de clase categoria, que cada subclase completa, como `nombre` en los estados de la cátedra."),
        ("def crear(cls, vehiculo_id: str, condicion: CondicionOperativa,", "Se declara el método de clase crear(), que fabrica el vehículo ignorando la capacidad. TransportePersonas lo redefine porque la necesita."),
        ("def capacidad_evacuados(self):", "Se declara la propiedad capacidad_evacuados en la base, que devuelve None. Así no hace falta getattr ni preguntar la clase."),
        ("def verificar_rescate(self):", "Por defecto el vehículo lanza VehiculoIncompatible: no sirve para rescatar, salvo que su clase lo redefina."),
        ("super().__init__(vehiculo_id, condicion)", "TransportePersonas valida su capacidad y después llama al constructor de la base con super().__init__()."),
        ("if cantidad_personas > self._capacidad_evacuados:", "PV06: si hay más personas que plazas, lanza VehiculoIncompatible. 8 personas no entran en un transporte de 6."),
        ("class VehiculoRescate >> pass", "VehiculoRescate redefine verificar_rescate() sin hacer nada (pass): sirve para rescatar. No hay ningún if que compare categorías."),
    ],
    "clases-flota": [
        ("self._bases = {}", "Se crean los diccionarios de bases y unidades: la flota es la única que ve todas las unidades a la vez."),
        ("def incorporar_personal(", "Se declara incorporar_personal(): antes de sumar una persona a una unidad, verifica que no esté en otra (§5.2)."),
        ("unidad.id != salvo_unidad_id and unidad.tiene_persona(persona_id)", "Se recorren las demás unidades llamando a tiene_persona(): si alguna ya la tiene, se lanza RecursoDuplicado."),
    ],
    "clases-registro": [
        ("if len(recursos) == 0:", "Si el registro no dice sobre qué recursos actuó, se lanza RegistroInvalido."),
        ("detalle_en_texto[clave] = str(detalle[clave])", "Se convierte cada valor del detalle a texto con str(): así se guarda igual en Mongo."),
        ("def detalle(self):", "La propiedad detalle devuelve una copia del diccionario: si alguien la modifica, el registro no cambia. El historial no se altera (PV17)."),
    ],
    "clases-estados": [
        ("raise self._operacion_no_admitida(\"asignarse\")", "La base _Estado lanza MisionEnEstadoInvalido para todas las operaciones. Cada estado redefine solo las que admite."),
        ("return _Asignada()", "_Pendiente redefine asignar() y devuelve un objeto _Asignada: el estado decide cuál es el siguiente."),
        ("def verificar_concluida(self):", "Se usa al cerrar la emergencia: por defecto lanza MisionSinConcluir; _Finalizada y _Cancelada lo redefinen para no hacer nada."),
        ("_CLASE_DE_ESTADO = {", "Se declara un diccionario que traduce el nombre guardado en Mongo a la clase del estado (factory simple)."),
    ],
    "clases-errores": [
        ("class ErrorDeDominio(Exception):", "Se declara la excepción base de todo el dominio. La API la traduce a 422 si no hay un manejador más específico."),
        ("class AsignacionRechazada(ErrorDeDominio):", "Se declara la familia de rechazos de asignación (§8.2); las excepciones de abajo heredan de esta."),
        ("class UnidadOcupada(AsignacionRechazada, UnidadComprometida):", "Herencia múltiple: UnidadOcupada es a la vez un rechazo de asignación y una unidad comprometida."),
        ("class NoEsJefeDeLaUnidad(ErrorDeDominio):", "Se declara la excepción para quien no es el jefe de la unidad. La API la traduce a 403: existe, pero no le corresponde."),
    ],
    # ── Relaciones ──
    "relaciones-r-notas": [
        ("self._notas = []", "Atributo privado _notas: una LISTA, porque la relación es 0..* (muchas notas o ninguna). Arranca vacía."),
        ("self._descarte = None", "Atributo privado _descarte: arranca en None porque la relación es 0..1 (un descarte o ninguno)."),
        ("self._notas.append(nota)", "En el método agregar_nota() se agrega la nota a la lista. Es el ÚNICO lugar donde se agregan notas, después de verificar estado y autor."),
        ("self._descarte = descarte", "En el método descartar() se asigna el atributo _descarte, una sola vez: después el estado ya no deja descartar."),
    ],
    "relaciones-r-crea": [
        ("emergencia = Emergencia(self._id", "En el método aceptar() se llama al constructor Emergencia(...): el aviso CREA la emergencia con sus datos (id, reportante, ubicación) y los confirmados."),
        ("return emergencia", "El método aceptar() devuelve la emergencia y el aviso NO la guarda en ningún atributo: por eso es dependencia (⇢) y no asociación."),
        ("estado_siguiente = self._estado.aceptar()", "Se llama al método aceptar() del estado: solo _Pendiente lo permite. Así un aviso origina como máximo una emergencia (1 → 0..1)."),
    ],
    "relaciones-r-misiones": [
        ("self._misiones = {}", "Atributo privado _misiones: un DICCIONARIO id → misión, porque la relación es 0..*. La misión vive dentro de la emergencia."),
        ("self._misiones[mision.id] = mision", "En el método crear_mision() se agrega la misión al diccionario. Es el único lugar donde entran misiones."),
        ("vistas.append(mision.vista())", "En la propiedad misiones se llama al método vista() de cada misión: hacia afuera salen fotos de solo lectura (VistaMision), nunca la misión real."),
    ],
    "relaciones-r-novedades": [
        ("self._novedades = []", "Atributo privado _novedades: una lista (0..*). Se agregan en el método registrar_novedad()."),
        ("self._resultado = None", "Atributo privado _resultado: None (0..1). Se asigna solo en el método finalizar()."),
    ],
    "relaciones-r-herencia-mision": [
        ("class Evacuacion(Mision):", "Evacuacion hereda de Mision (abstracta). Hereda los métodos asignar(), iniciar(), finalizar(), cancelar()… y define solo lo suyo."),
        ("situaciones_admitidas = (TipoSituacion.INUNDACION, TipoSituacion.INCENDIO)", "Atributo de clase situaciones_admitidas: en qué emergencias se admite (§6.4). Lo lee el método verificar_situacion() de la base."),
        ("puestos = (Competencia.CONDUCCION, Competencia.EVACUACION)", "Atributo de clase puestos: qué personas pide (un conductor y un evacuador). Lo lee el método verificar_personal() de la base."),
        ("vehiculo.verificar_evacuacion(self._cantidad_personas)", "Método verificar_vehiculo() de Evacuacion: se llama al método verificar_evacuacion() del VEHÍCULO, pasándole cuántas personas hay que trasladar."),
        ("class Evacuacion >> pass", "Método verificar_equipamiento() de Evacuacion: pass, evacuar no pide equipo."),
        ("class Rescate(Mision):", "Rescate también hereda de Mision."),
        ("puestos = (Competencia.CONDUCCION, Competencia.RESCATE, Competencia.RESCATE)", "Atributo puestos: un conductor y DOS rescatistas distintos (§6.2)."),
        ("vehiculo.verificar_rescate()", "Método verificar_vehiculo() de Rescate: se llama al método verificar_rescate() del vehículo. Solo VehiculoRescate lo deja pasar."),
        ("self._exigir_equipo(unidad, CategoriaEquipo.EQUIPO_DE_RESCATE)", "Método verificar_equipamiento() de Rescate: se llama al método _exigir_equipo() de la base (heredado) pidiendo un equipo de rescate."),
        ("class AsistenciaSanitaria(Mision):", "AsistenciaSanitaria también hereda de Mision."),
        ("vehiculo.verificar_asistencia()", "Método verificar_vehiculo() de AsistenciaSanitaria: se llama al método verificar_asistencia() del vehículo. Solo Ambulancia lo deja pasar."),
        ("self._exigir_equipo(unidad, CategoriaEquipo.EQUIPO_SANITARIO)", "Pide un equipo sanitario con el mismo método heredado _exigir_equipo()."),
    ],
    "relaciones-r-unidad": [
        ("class _SinUnidad(_Asignacion):", "Clase _SinUnidad (Null Object): «no tener unidad» también es un objeto, con los mismos métodos que _ConUnidad."),
        ("class _SinUnidad >> pass", "Método liberar() de _SinUnidad: pass, no hay nada que liberar. Así no hace falta preguntar `if unidad is None`."),
        ("raise NoEsJefeDeLaUnidad(\"La misión no tiene una unidad asignada\")", "Método exigir_jefe() de _SinUnidad: sin unidad nadie es el jefe, lanza NoEsJefeDeLaUnidad (403)."),
        ("self._unidad = unidad", "Atributo privado _unidad de _ConUnidad: guarda la unidad real. Esta es la asociación Misión → Unidad."),
        ("self._unidad.liberar(mision_id)", "Método liberar() de _ConUnidad: se llama al método liberar() de la unidad real (le delega el trabajo)."),
    ],
    "relaciones-r-flota": [
        ("self._bases = {}", "Atributo privado _bases: diccionario id → BaseOperativa. La flota es dueña de las bases (composición)."),
        ("self._unidades = {}", "Atributo privado _unidades: diccionario id → Unidad. Como la flota ve TODAS las unidades, sus métodos _exigir_*_libre() controlan que ningún recurso esté en dos."),
    ],
    "relaciones-r-personal": [
        ("personal_por_id = {}", "En el constructor se arma el diccionario que después queda en el atributo _personal. Nunca está vacío: siempre está el jefe (1..*)."),
        ("raise RecursoDuplicado(\"Una persona no puede figurar dos veces en la unidad\")", "Si una persona aparece dos veces, se lanza RecursoDuplicado."),
        ("equipamiento_por_id = {}", "Diccionario que queda en el atributo _equipamiento: puede estar vacío (0..*)."),
        ("self._vehiculo = vehiculo", "Atributo privado _vehiculo: exactamente uno. Se reemplaza con el método cambiar_vehiculo(), nunca se borra."),
    ],
    "relaciones-r-herencia-vehiculo": [
        ("categoria: CategoriaVehiculo", "Atributo de clase categoria: cada subclase pone la suya (AMBULANCIA, VEHICULO_DE_RESCATE…). Es solo el nombre: no se usa para decidir con if."),
        ("def verificar_evacuacion(", "Método verificar_evacuacion(cantidad) de la BASE: lo llama la misión Evacuacion. Por defecto lanza VehiculoIncompatible: un vehículo cualquiera NO sirve para evacuar."),
        ("def verificar_rescate(self):", "Método verificar_rescate() de la base: lo llama la misión Rescate. Por defecto, rechaza."),
        ("def verificar_asistencia(self):", "Método verificar_asistencia() de la base: lo llama la misión AsistenciaSanitaria. Por defecto, rechaza."),
        ("class TransportePersonas(Vehiculo):", "TransportePersonas hereda de Vehiculo y agrega el atributo _capacidad_evacuados."),
        ("if cantidad_personas > self._capacidad_evacuados:", "Redefine verificar_evacuacion(): sirve solo si entran todas las personas; si no, lanza. verificar_rescate() y verificar_asistencia() los hereda: siguen rechazando."),
        ("class VehiculoRescate(Vehiculo):", "VehiculoRescate hereda de Vehiculo."),
        ("class VehiculoRescate >> pass", "Redefine verificar_rescate() con pass: no lanza, entonces SÍ sirve para rescatar. Los otros dos métodos los hereda de la base y siguen rechazando."),
        ("class Ambulancia(Vehiculo):", "Ambulancia hereda de Vehiculo."),
        ("class Ambulancia >> pass", "Redefine verificar_asistencia() con pass: sirve para asistencia sanitaria. NO redefine verificar_rescate(): si se la manda a un rescate, se ejecuta el de la base y lanza (recorrido C2, 409)."),
    ],
    "relaciones-r-historial": [
        ("self._registros = [primer_registro]", "Atributo privado _registros: una lista que nace con el primer registro (1..*). Solo crece: la propiedad registros devuelve una tupla, que no se puede modificar."),
    ],
    # ── Arquitectura ──
    "arquitectura-capas": [
        ("aplicacion.state.servicio_avisos = ServicioAvisos(repos.avisos, repos.emergencias, reloj)", "Se crea cada servicio una sola vez, pasándole sus repositorios (inyección de dependencias)."),
        ("if repositorios is not None:", "Si se pasan repositorios (los tests), se usan esos, en memoria; si no, se conecta a MongoDB."),
        ("base = conexion.conectar()", "Se llama a conectar() para abrir la conexión a MongoDB."),
        ("aplicacion.include_router(RouterAvisos().router)", "Se registra el router de avisos; cada módulo aporta el suyo."),
    ],
    "arquitectura-repositorio": [
        ("class RepositorioEmergencias(Protocol):", "Se declara el contrato con Protocol: qué métodos tiene que tener un repositorio de emergencias."),
        ("def guardar(self, emergencia: Emergencia): ...", "Recibe objetos del dominio: el servicio nunca ve un documento de Mongo."),
    ],
    "arquitectura-documento": [
        ("VERSION_ESQUEMA = 3", "Se declara la versión actual del documento: cada documento guarda con qué versión se escribió."),
        ("def _de_v2_a_v3(documento: dict):", "Se declara la función que pasa un documento de la versión 2 a la 3. Si cambia la forma de guardar, se agrega una función así y el dominio no se toca."),
        ("mision_migrada = dict(mision)", "Se trabaja sobre una copia con dict(): el documento original no se modifica."),
        ("_MIGRACIONES = {1: _de_v1_a_v2, 2: _de_v2_a_v3}", "Se declara el diccionario versión → función. migrar() aplica una por una las que falten hasta llegar a la actual."),
    ],
    "arquitectura-seguridad": [
        ("return Usuario.desde_token(verificador.verificar(credenciales.credentials))", "Se llama a verificar() para validar la firma del token contra Keycloak y después a Usuario.desde_token() para armar el usuario con su perfil."),
        ("raise HTTPException(status.HTTP_401_UNAUTHORIZED, \"Falta el token\"", "Si no viene token, responde 401."),
        ("def requiere(*perfiles: Perfil):", "Se declara requiere(), que arma la verificación de perfil de cada ruta: Depends(requiere(Perfil.OPERADOR))."),
        ("if not usuario.tiene_alguno_de(perfiles):", "Se llama a tiene_alguno_de(): si el perfil no es el pedido, responde 403 antes de llegar al router."),
    ],
    "arquitectura-errores-http": [
        ("ERRORES_PROHIBIDO = (", "Se declara la lista de errores que significan «existe, pero no te corresponde»: 403."),
        ("ERRORES_DE_CONFLICTO = (", "Se declara la lista de errores que chocan con el estado actual: 409."),
        ("aplicacion.add_exception_handler(errores.ErrorDeDominio, _dato_invalido)", "Se registra el manejador general: cualquier otro error del dominio responde 422."),
        ("for clase_de_error in ERRORES_DE_CONFLICTO:", "Se registra cada error con su manejador; FastAPI elige solo el más específico."),
    ],
    "arquitectura-docker": [
        ("  api:", "Se declara el servicio api: la aplicación, construida con el Dockerfile del proyecto."),
        ("  db:", "Se declara el servicio db: MongoDB, con un volumen para que los datos no se pierdan al reiniciar."),
        ("  mongo-express:", "Se declara mongo-express: una página web para mirar la base crce en http://localhost:8081 (admin / admin)."),
        ("image: quay.io/keycloak", "Se declara el servicio keycloak, que importa el realm crce con los cinco perfiles."),
    ],
}

# Para las pruebas de cada PV (se generan solas a partir del código del test).
EXPLICACION_DE_PRUEBA = [
    ("with pytest.raises(", "Se usa pytest.raises(), que hace pasar el test solo si el dominio lanza esa excepción: la operación tiene que rechazarse."),
    ("assert_rechazada_sin_cambios(", "Se llama a assert_rechazada_sin_cambios(), que verifica que, además del rechazo, no cambió nada (PV18)."),
    ("asignar_rechazada_sin_cambios(", "Se llama a una función de ayuda que verifica el rechazo y que no cambió nada (PV18)."),
    ("assert ", "Se usa assert para verificar el resultado esperado: si no se cumple, el test falla."),
]


# ══ Métodos clave: una ficha por método, explicado línea por línea ══
# Se muestran en «Las clases», justo después de la ficha de su clase (DESPUES_DE).

METODOS = [
    {"despues_de": "aviso", "id": "aviso-agregar-nota", "titulo": "Aviso · agregar_nota()", "recorrido": "A2",
     "codigo": {"archivo": "dominio/aviso.py", "metodos": ["Aviso.agregar_nota"]},
     "ficha": [
         ["Para qué", "El reportante agrega información a su aviso mientras todavía está pendiente (R2)."],
         ["Qué recibe", ["autor_id: quién escribe la nota (sale del token)", "texto: lo que agrega",
                         "fecha_hora: cuándo (la pasa el servicio)"]],
         ["Dónde se usa", "POST /avisos/{aviso_id}/notas → Router.agregar_nota → ServicioAvisos.agregar_nota → "
                          "aviso.agregar_nota()."],
         ["Cómo funciona", "Primero verifica todo (estado, autor, datos de la nota) y recién al final modifica el aviso."],
     ],
     "lineas": [
         ("self._estado.permitir_nota()", "Se le pregunta al estado si admite notas. _Pendiente no hace nada; _Aceptado y _Descartado lanzan AvisoNoPendiente (409)."),
         ("if autor_id != self._reportante_id:", "Se compara quién escribe con el reportante del aviso."),
         ("raise NotaDeOtroAutor(", "Si no es el mismo, se lanza NotaDeOtroAutor: la API responde 403."),
         ("nota = Nota(autor_id, texto, fecha_hora)", "Se crea la Nota. Su constructor valida el texto: si está vacío lanza NotaInvalida y no se sigue."),
         ("registro = Registro(autor_id, fecha_hora, Operacion.NOTA_AGREGADA", "Se arma el registro para el historial (§9)."),
         ("self._notas.append(nota)", "Recién acá cambia el aviso: se agrega la nota a la lista privada."),
         ("self._registros.append(registro)", "Se agrega el registro al historial."),
         ("return nota", "Devuelve la nota creada; el router la convierte en JSON."),
     ]},
    {"despues_de": "aviso-agregar-nota", "id": "aviso-descartar", "titulo": "Aviso · descartar()",
     "codigo": {"archivo": "dominio/aviso.py", "metodos": ["Aviso.descartar"]},
     "ficha": [
         ["Para qué", "El operador decide que el aviso no amerita una emergencia y lo descarta con una justificación (R4)."],
         ["Qué recibe", ["operador_id: quién descarta", "justificacion: por qué (obligatoria)", "fecha_hora: cuándo"]],
         ["Dónde se usa", "POST /avisos/{aviso_id}/descarte → Router.descartar → ServicioAvisos.descartar → aviso.descartar()."],
         ["Quién hace qué", ["Este método es el que DESCARTA.", "Descarte: guarda quién, por qué y cuándo.",
                             "_Descartado: el estado en que queda el aviso.", "EstadoAviso.DESCARTADO: su nombre en el JSON y en Mongo."]],
     ],
     "lineas": [
         ("estado_siguiente = self._estado.descartar()", "Se le pide al estado el siguiente: _Pendiente devuelve _Descartado(); los otros lanzan AvisoNoPendiente. Se guarda en una variable, todavía no se asigna."),
         ("descarte = Descarte(operador_id, justificacion, fecha_hora)", "Se crea el Descarte. Si la justificación está vacía, lanza JustificacionVacia y el aviso queda igual."),
         ("registro = Registro(operador_id, fecha_hora, Operacion.AVISO_DESCARTADO,", "Se arma el registro con la justificación en el detalle."),
         ("self._descarte = descarte", "Recién ahora cambia el aviso: se guarda el descarte…"),
         ("self._estado = estado_siguiente", "…se pasa al estado descartado…"),
         ("self._registros.append(registro)", "…y se agrega el registro al historial."),
     ]},
    {"despues_de": "aviso-descartar", "id": "aviso-aceptar", "titulo": "Aviso · aceptar()", "recorrido": "A3",
     "codigo": {"archivo": "dominio/aviso.py", "metodos": ["Aviso.aceptar"]},
     "ficha": [
         ["Para qué", "El operador acepta el aviso: confirma o corrige el tipo y la gravedad, y del aviso nace UNA "
                      "emergencia (§2.2, §7.1). Los datos originales del aviso no se pisan."],
         ["Qué recibe", ["operador_id: quién acepta (sale del token)",
                         "tipo y gravedad: los CONFIRMADOS por el operador",
                         "fecha_hora: el momento de aceptación (después desempata la prioridad)"]],
         ["Qué devuelve", "La Emergencia nueva. El servicio la guarda en la colección emergencias."],
         ["Dónde se usa", "POST /avisos/{aviso_id}/aceptacion → Router.aceptar → ServicioAvisos.aceptar → "
                          "aviso.aceptar(). Se ve ejecutarse en el recorrido A3."],
         ["Cómo funciona", "Tres pasos: 1) preguntarle al estado, 2) crear la emergencia, 3) recién ahí cambiar el aviso."],
     ],
     "lineas": [
         ("estado_siguiente = self._estado.aceptar()", "Paso 1. Se le pregunta al estado: _Pendiente devuelve _Aceptado(); si ya estaba aceptado o descartado lanza AvisoNoPendiente (409). Se guarda en una variable: el aviso todavía no cambió."),
         ("emergencia = Emergencia(self._id", "Paso 2. Se llama al constructor de Emergencia con los datos del aviso (id, reportante, ubicación) y los confirmados (tipo, gravedad). Si algo no es válido, Emergencia lanza y el aviso sigue pendiente."),
         ("registro = Registro(operador_id, fecha_hora, Operacion.AVISO_ACEPTADO,", "Se arma el registro del historial, con el aviso y la emergencia como recursos afectados."),
         ("self._estado = estado_siguiente", "Paso 3. Recién ahora cambia el aviso: pasa a aceptado. Un segundo aceptar() ya va a encontrar _Aceptado."),
         ("self._registros.append(registro)", "Se agrega el registro al historial del aviso."),
         ("return emergencia", "Se devuelve la emergencia. El aviso no la guarda: la relación es de dependencia."),
     ]},
    {"despues_de": "emergencia", "id": "emergencia-crear-mision", "titulo": "Emergencia · crear_mision()", "recorrido": "B1",
     "codigo": {"archivo": "dominio/emergencia.py", "metodos": ["Emergencia.crear_mision"]},
     "ficha": [
         ["Para qué", "El operador agrega una misión a la emergencia (§2.2)."],
         ["Qué recibe", "La misión ya creada por la fábrica (crear_mision en fabricas.py), el operador y la fecha."],
         ["Dónde se usa", "POST /emergencias/{id}/misiones → ServicioEmergencias.crear_mision → emergencia.crear_mision()."],
     ],
     "lineas": [
         ("self._estado.permitir_modificaciones()", "Se le pregunta al estado: si la emergencia está cerrada, lanza EmergenciaCerrada."),
         ("mision.verificar_situacion(self._tipo)", "Se le pregunta a la misión si sirve para este tipo de situación (§6.4). Una evacuación en un accidente vial se rechaza acá."),
         ("registro = Registro(operador_id, fecha_hora, Operacion.MISION_CREADA,", "Se arma el registro del historial."),
         ("self._misiones[mision.id] = mision", "Se guarda la misión en el diccionario privado: desde ahora vive dentro de la emergencia."),
         ("self._registros.append(registro)", "Se agrega el registro."),
     ]},
    {"despues_de": "emergencia-crear-mision", "id": "emergencia-asignar", "titulo": "Emergencia · asignar_mision()", "recorrido": "C3",
     "codigo": {"archivo": "dominio/emergencia.py", "metodos": ["Emergencia.asignar_mision"]},
     "ficha": [
         ["Para qué", "El operador asigna una unidad a una misión. La emergencia es la puerta: nadie asigna una misión sin pasar por acá."],
         ["Qué recibe", ["mision_id: la misión", "unidad: la unidad elegida, ya buscada en la flota", "operador_id y fecha_hora"]],
         ["Dónde se usa", "POST /emergencias/{id}/misiones/{mision_id}/asignacion → ServicioEmergencias.asignar → acá."],
     ],
     "lineas": [
         ("self._estado.permitir_modificaciones()", "La emergencia tiene que estar abierta."),
         ("mision = self._buscar_mision(mision_id)", "Se busca la misión en el diccionario; si no está, NoEncontrado (404)."),
         ("registro = Registro(operador_id, fecha_hora, Operacion.MISION_ASIGNADA,", "Se prepara el registro."),
         ("mision.asignar(unidad)", "Se delega en la misión, que verifica su estado y le pide a la unidad que se comprometa. Si algo falla, la excepción sale de acá y no se registra nada."),
         ("self._registros.append(registro)", "Solo si la asignación salió bien, se agrega el registro."),
     ]},
    {"despues_de": "emergencia-asignar", "id": "emergencia-cerrar", "titulo": "Emergencia · cerrar()", "recorrido": "D5",
     "codigo": {"archivo": "dominio/emergencia.py", "metodos": ["_Abierta.cerrar", "Emergencia.cerrar"]},
     "ficha": [
         ["Para qué", "El supervisor cierra la emergencia cuando ya no queda nada en curso (§7.2)."],
         ["Regla", "Ninguna misión puede estar pendiente, asignada o en ejecución, y al menos una tiene que haber terminado satisfactoria."],
         ["Dónde se usa", "POST /emergencias/{id}/cierre → ServicioEmergencias.cerrar → emergencia.cerrar() → _Abierta.cerrar()."],
     ],
     "lineas": [
         ("estado_siguiente = self._estado.cerrar(list(self._misiones.values()))", "Emergencia.cerrar le pasa todas sus misiones al estado. Si está abierta, corre _Abierta.cerrar (arriba)."),
         ("mision.verificar_concluida()", "A cada misión se le pregunta si concluyó. Las pendientes, asignadas o en ejecución lanzan MisionSinConcluir."),
         ("hay_una_exitosa = False", "Se arranca suponiendo que ninguna fue exitosa."),
         ("if mision.es_exitosa():", "Se le pregunta a cada misión. Solo una finalizada con resultado satisfactorio dice que sí."),
         ("raise SinMisionExitosa(", "Si ninguna fue exitosa, no se cierra."),
         ("return _Cerrada()", "Todo bien: el estado siguiente es _Cerrada."),
         ("self._estado = estado_siguiente", "Recién ahora la emergencia queda cerrada."),
     ]},
    {"despues_de": "mision", "id": "mision-asignar", "titulo": "Misión · asignar()",
     "codigo": {"archivo": "dominio/mision.py", "metodos": ["Mision.asignar"]},
     "ficha": [
         ["Para qué", "Vincula la misión con una unidad. Lo llama Emergencia.asignar_mision."],
         ["Cómo funciona", "Cuatro líneas: estado, compromiso de la unidad, guardar la unidad, cambiar el estado."],
     ],
     "lineas": [
         ("estado_siguiente = self._estado.asignar()", "Solo una misión pendiente se asigna: _Pendiente devuelve _Asignada(); los otros estados lanzan MisionEnEstadoInvalido."),
         ("unidad.comprometer(self)", "Se le pide a la unidad que se comprometa: verifica las 7 condiciones de §8.2. Si alguna falla, lanza y la misión sigue pendiente."),
         ("self._asignacion = _ConUnidad(unidad)", "Se reemplaza _SinUnidad por _ConUnidad: desde ahora la misión conoce su unidad."),
         ("self._estado = estado_siguiente", "La misión pasa a asignada."),
     ]},
    {"despues_de": "mision-asignar", "id": "mision-finalizar", "titulo": "Misión · finalizar()", "recorrido": "D4",
     "codigo": {"archivo": "dominio/mision.py", "metodos": ["Mision.finalizar"]},
     "ficha": [
         ["Para qué", "El jefe de la unidad informa el resultado y las tareas, y la unidad queda libre (§2.3)."],
         ["Dónde se usa", "POST …/misiones/{id}/finalizacion → Emergencia.finalizar_mision → acá."],
     ],
     "lineas": [
         ("estado_siguiente = self._estado.finalizar()", "Solo se finaliza una misión en ejecución."),
         ("self._asignacion.exigir_jefe(jefe_id)", "Se verifica que quien finaliza sea el jefe de ESA unidad (si no, 403)."),
         ("resultado_final = Resultado(resultado, tareas, fecha_hora)", "Se crea el Resultado: si faltan las tareas, lanza y no se libera nada."),
         ("self._asignacion.liberar(self._id)", "Se libera la unidad: _ConUnidad le pide a la unidad que suelte la misión."),
         ("self._resultado = resultado_final", "Se guarda el resultado."),
         ("self._estado = estado_siguiente", "La misión pasa a finalizada."),
     ]},
    {"despues_de": "unidad", "id": "unidad-comprometer", "titulo": "Unidad · comprometer()", "recorrido": "C3",
     "codigo": {"archivo": "dominio/unidad.py", "metodos": ["Unidad.comprometer"]},
     "ficha": [
         ["Para qué", "Es el corazón de la asignación: verifica que la unidad pueda hacer la misión y, si puede, la reserva (§8.2)."],
         ["Qué recibe", "La misión. La unidad sabe qué tiene; la misión sabe qué pide."],
         ["Dónde se usa", "Lo llama Mision.asignar (y reasignar). Se ve en los recorridos C1, C2 y C3."],
         ["Cómo funciona", "Siete pasos en orden. Si uno falla, lanza su excepción y la unidad queda como estaba."],
     ],
     "lineas": [
         ("self._condicion.verificar_habilitada()", "1. ¿Está habilitada? En mantenimiento o fuera de servicio lanza UnidadNoHabilitada (State)."),
         ("if self._mision_id is not None:", "2. ¿Está libre? Si ya tiene una misión…"),
         ("raise UnidadOcupada(", "…lanza UnidadOcupada: una unidad, una misión a la vez (PV10)."),
         ("self._vehiculo.verificar_operativo()", "3. ¿El vehículo está operativo?"),
         ("mision.verificar_vehiculo(self._vehiculo)", "4. ¿El vehículo sirve para ESTA misión? Doble despacho: la misión le pregunta al vehículo (PV08)."),
         ("mision.verificar_personal(self.personal)", "5. ¿Hay personas distintas para cada puesto? (PV06, PV07)."),
         ("mision.verificar_equipamiento(self)", "6. ¿Tiene el equipo operativo que pide la misión? (PV09)."),
         ("self._mision_id = mision.id", "7. Pasó todo: se guarda el id de la misión. Esta es la línea donde la unidad queda reservada."),
     ]},
    {"despues_de": "unidad-comprometer", "id": "unidad-retirar", "titulo": "Unidad · retirar_personal()", "recorrido": "C4",
     "codigo": {"archivo": "dominio/unidad.py", "metodos": ["Unidad.retirar_personal"]},
     "ficha": [
         ["Para qué", "El responsable de recursos saca a una persona de la unidad (§2.4)."],
         ["Dónde se usa", "DELETE /unidades/{unidad_id}/personal/{persona_id} → ServicioRecursos.retirar_personal → acá."],
     ],
     "lineas": [
         ("self._exigir_modificable()", "Si la unidad tiene una misión, lanza UnidadComprometida: no se modifica (§8.4, recorrido C4)."),
         ("if persona_id not in self._personal:", "¿La persona pertenece a la unidad? Se busca su id en el diccionario."),
         ("raise NoEncontrado(", "Si no está, 404."),
         ("if persona_id == self._jefe_id:", "El jefe no se puede retirar: la unidad siempre necesita jefe."),
         ("registro = Registro(actor_id, fecha_hora, Operacion.PERSONAL_RETIRADO,", "Se prepara el registro."),
         ("del self._personal[persona_id]", "Recién acá se saca a la persona del diccionario."),
         ("self._registros.append(registro)", "Se agrega el registro al historial de la unidad."),
     ]},
    {"despues_de": "flota", "id": "flota-incorporar", "titulo": "Flota · incorporar_personal()",
     "codigo": {"archivo": "dominio/flota.py", "metodos": ["Flota.incorporar_personal", "Flota._exigir_persona_libre"]},
     "ficha": [
         ["Para qué", "Sumar una persona a una unidad sin que quede en dos unidades a la vez (§5.2)."],
         ["Por qué lo hace la Flota", "Una unidad solo ve su propio personal. La Flota ve todas las unidades: es la única que puede saber si la persona ya está en otra."],
     ],
     "lineas": [
         ("unidad = self.unidad(unidad_id)", "Se busca la unidad; si no existe, 404."),
         ("self._exigir_persona_libre(persona.id, unidad_id)", "Se verifica que la persona no esté en ninguna OTRA unidad."),
         ("unidad.incorporar_personal(persona, actor_id, fecha_hora)", "Recién ahí se le pide a la unidad que la incorpore (que a su vez verifica no estar comprometida)."),
         ("for unidad in self._unidades.values():", "_exigir_persona_libre recorre todas las unidades…"),
         ("if unidad.id != salvo_unidad_id and unidad.tiene_persona(persona_id):", "…salteando la unidad destino, y les pregunta si tienen a la persona…"),
         ("raise RecursoDuplicado(", "…si alguna la tiene, RecursoDuplicado (409)."),
     ]},
    {"despues_de": "recursos", "id": "distribucion", "titulo": "existe_distribucion()", "recorrido": "C3",
     "codigo": {"archivo": "dominio/distribucion.py", "funciones": ["existe_distribucion", "_sin_la_persona"]},
     "ficha": [
         ["Para qué", "Responde si se pueden cubrir todos los puestos de una misión con personas DISTINTAS (§5.3)."],
         ["Ejemplo (PV07)", "Rescate pide conducción, rescate, rescate. Ana (conducción + rescate), Bruno (conducción) y Carla (rescate): Bruno conduce, Ana y Carla rescatan."],
         ["Cómo piensa", "Toma el primer puesto y prueba con cada persona que sabe hacerlo; para cada prueba, se pregunta lo mismo con los puestos y las personas que quedan. Si alguna prueba funciona, existe."],
     ],
     "lineas": [
         ("if len(puestos) == 0:", "Si no quedan puestos por cubrir…"),
         ("return True", "…ya está: se pudo."),
         ("primer_puesto = puestos[0]", "Se toma el primer puesto pendiente."),
         ("puestos_restantes = puestos[1:]", "Y se separan los que quedan."),
         ("if persona.tiene(primer_puesto):", "Para cada persona: ¿sabe hacer este puesto?"),
         ("personas_restantes = _sin_la_persona(personas, indice)", "Si sabe, se la saca de la lista: no puede cubrir dos puestos."),
         ("if existe_distribucion(puestos_restantes, personas_restantes):", "Se repite la misma pregunta con lo que queda (la función se llama a sí misma)."),
         ("return False", "Nadie pudo cubrir el primer puesto: no existe la distribución."),
     ]},
]


# ══ Verlo funcionando: todos los enlaces en un lugar ══════════

FUNCIONANDO = {
    "id": "funcionando", "tipo": "fichas", "titulo": "Verlo funcionando", "minutos": 3, "estacion": "cliente",
    "idea": "Todo lo explicado corre de verdad. Desde acá se abre cada parte.",
    "items": [
        {"id": "enlaces", "titulo": "Claves de acceso", "vista": "enlaces",
         "enlaces": [
             ["Con el sistema levantado (docker compose up -d --build)", [
                 ["Interfaz web", "http://localhost:8000/app/", "La aplicación: se entra con un usuario de la tabla y cada perfil ve sus pantallas."],
                 ["FastAPI · Swagger", "http://localhost:8000/docs", "Todas las rutas con sus DTO. Authorize + token para probarlas en vivo."],
                 ["FastAPI · ReDoc", "http://localhost:8000/redoc", "La misma documentación, en formato de lectura."],
                 ["Estado del servicio", "http://localhost:8000/estado", "GET /estado: responde si la API está en línea."],
                 ["MongoDB · mongo-express", "http://localhost:8081/db/crce/", "La base crce en el navegador: colecciones avisos, emergencias, bases y unidades, con sus documentos."],
                 ["Keycloak · consola", "http://localhost:8080/admin/master/console/#/crce", "Usuarios, perfiles (roles) y el cliente crce-api. Entrar con admin / admin."],
                 ["Keycloak · realm crce", "http://localhost:8080/realms/crce/.well-known/openid-configuration", "La configuración pública del realm: de acá la API toma las claves que verifican los tokens."],
             ]],
             ["En línea", [
                 ["Repositorio en GitHub", "https://github.com/franacu/ProyectoFinal-PP5", "El código, los tests y el README con los pasos para levantarlo."],
                 ["Este recorrido", "https://franacu.github.io/ProyectoFinal-PP5/", "La portada publicada en GitHub Pages."],
             ]],
         ],
         "ficha": [["Keycloak · consola de administración", ["Usuario: admin", "Contraseña: admin",
                                                             "Realm master. Adentro, cambiar al realm crce."]],
                   ["Usuarios del sistema · contraseña crce2026", ["hospital · reportante", "municipio · reportante",
                                                                  "operador1 · operador",
                                                                  "ana · jefe de U-rescate-1", "diego · jefe de U-rescate-2",
                                                                  "gabi · jefe de U-ambulancia-1", "ines · jefe de U-transporte-1",
                                                                  "recursos1 · responsable de recursos",
                                                                  "supervisor1 · supervisor"]],
                   ["MongoDB · mongo-express (http://localhost:8081)", ["Usuario: admin", "Contraseña: admin"]],
                   ["MongoDB · conexión directa (Compass o mongosh)", ["Usuario: root", "Contraseña: example", "Base: crce",
                                "mongodb://root:example@localhost:27017/?authSource=admin"]]]},
    ],
}
