"""Textos del reproductor: qué es cada pedido, cómo se encadenan y qué hace cada función que se ejecuta."""

# Cómo se relacionan los pedidos de cada etapa (se muestra arriba de la lista de pedidos).
ENCADENAN = {
    "arranque": [["S0", "Arranca el servidor: se arma la aplicación, se conecta a Mongo y se crean los servicios. "
                        "Pasa UNA sola vez."],
                 ["A1…", "Recién después llegan los pedidos, que usan esos mismos servicios."]],
    "aviso": [["A1", "El hospital crea el aviso: queda pendiente."],
              ["A2", "El mismo hospital le agrega una nota."],
              ["A3", "El operador lo acepta y nace la emergencia."],
              ["A4", "El operador intenta aceptarlo otra vez: el estado lo rechaza (409)."]],
    "mision": [["B1", "El operador crea una misión de rescate en la emergencia de A3."],
               ["B2", "Intenta una evacuación sin cantidad de personas: el dominio la rechaza (422)."]],
    "asignacion": [["C0", "El responsable de recursos pone U-rescate-2 en mantenimiento."],
                   ["C1", "Asignar la misión a U-rescate-2: rechazada, está en mantenimiento (409)."],
                   ["C2", "Asignarla a la ambulancia: rechazada, no sirve para rescatar (409)."],
                   ["C3", "Asignarla a U-rescate-1: aceptada, la unidad queda comprometida."],
                   ["C4", "Retirar a Carla de U-rescate-1 comprometida: rechazado (409)."]],
    "ejecucion": [["D1", "Diego, jefe de OTRA unidad, intenta iniciar la misión: 403."],
                  ["D2", "Ana, jefa de U-rescate-1, la inicia."],
                  ["D3", "Ana registra una novedad."],
                  ["D4", "Ana la finaliza: la unidad queda libre."],
                  ["D5", "El supervisor cierra la emergencia."]],
}

# Qué pide cada pedido, en palabras.
INTENCION = {
    "S0": "Todavía no llegó ningún pedido. Alguien levanta el backend con uvicorn app.main:app (o docker compose up).",
    "A1": "El hospital (perfil reportante) informa un incendio. Pide CREAR un aviso nuevo.",
    "A2": "El mismo hospital agrega información a SU aviso, que todavía está pendiente.",
    "A3": "El operador revisa el aviso, confirma tipo y gravedad y lo acepta: se pide crear la emergencia.",
    "A4": "El operador repite la aceptación del mismo aviso. Sirve para mostrar que el estado lo impide.",
    "B1": "El operador pide crear una misión de rescate dentro de la emergencia.",
    "B2": "El operador pide una evacuación pero no manda cuántas personas hay que evacuar.",
    "C0": "El responsable de recursos cambia la condición de servicio de U-rescate-2 a «en mantenimiento».",
    "C1": "El operador pide asignar la misión a U-rescate-2, que está en mantenimiento.",
    "C2": "El operador pide asignar la misión de rescate a U-ambulancia-1.",
    "C3": "El operador pide asignar la misión a U-rescate-1, que cumple todo.",
    "C4": "El responsable de recursos pide retirar a Carla de U-rescate-1, que ahora está comprometida.",
    "D1": "Diego, jefe de U-rescate-2, intenta iniciar una misión que NO es de su unidad.",
    "D2": "Ana, jefa de U-rescate-1, inicia su misión.",
    "D3": "Ana informa una novedad durante la ejecución.",
    "D4": "Ana finaliza la misión con resultado satisfactorio y las tareas realizadas.",
    "D5": "El supervisor pide cerrar la emergencia.",
}

# Qué hace cada función que aparece en las grabaciones.
DESCRIPCION = {
    # leer de Mongo y rearmar el objeto
    "RepositorioAvisosMongo.obtener": "Busca el documento del aviso en la colección avisos (find_one) y lo convierte en objeto.",
    "desde_documento": "Esquema: traduce el documento de Mongo al objeto del dominio (el camino inverso de a_documento).",
    "Aviso.restaurar": "Rearma el Aviso guardado: constructor normal + el estado, las notas y el historial que tenía.",
    "migrar": "Si el documento es de una versión vieja del esquema, lo lleva a la actual.",
    "_nota_desde_documento": "Convierte una nota guardada en un objeto Nota.",
    "registro_desde_documento": "Convierte un registro guardado en un objeto Registro.",
    "ubicacion_desde_documento": "Convierte la ubicación guardada en un objeto Ubicacion.",
    "fecha_desde_documento": "Se asegura de que la fecha leída tenga zona horaria (UTC).",
    "_descarte_desde_documento": "Convierte el descarte guardado en un Descarte, o None si no hay.",
    "_Pendiente.validar_descarte": "Un aviso pendiente no puede tener descarte guardado.",
    "_Aceptado.validar_descarte": "Un aviso aceptado no puede tener descarte guardado.",
    # arranque (S0)
    "crear_aplicacion": "Arma la aplicación FastAPI: le agrega los routers, las rutas del sistema y los manejadores de errores, y le indica qué hacer al arrancar (lifespan).",
    "crear_aplicacion.<locals>.lifespan": "Lo que corre UNA vez al arrancar el servidor (antes del yield) y al apagarlo (después).",
    "crear_aplicacion.<locals>._instalar_servicios": "Crea los tres servicios con sus repositorios y el reloj, y los guarda en app.state.",
    "ConexionMongo.conectar": "Crea el cliente de MongoDB, comprueba con ping que responda y devuelve la base crce.",
    "Repositorios.__init__": "Junta los tres repositorios en un solo objeto para pasárselos a los servicios.",
    "Router.__init__": "Crea el APIRouter y registra cada ruta con el método de esta clase que la atiende.",
    "RepositorioAvisosMongo.__init__": "El repositorio toma la colección avisos. Todavía no lee ni escribe nada.",
    "RepositorioEmergenciasMongo.__init__": "El repositorio toma la colección emergencias.",
    "RepositorioFlotaMongo.__init__": "El repositorio toma las colecciones bases y unidades.",
    "ServicioAvisos.__init__": "Constructor del servicio: guarda el repositorio de avisos, el de emergencias y el reloj.",
    "ServicioEmergencias.__init__": "Constructor: guarda el repositorio de emergencias, el de la flota y el reloj.",
    "ServicioRecursos.__init__": "Constructor: guarda el repositorio de la flota y el reloj.",
    "registrar_manejadores": "Le dice a FastAPI qué función responde cada excepción del dominio (422, 404, 403, 409, 500).",
    # dependencias y seguridad
    "servicio_de_avisos": "Dependencia de FastAPI: entrega el ServicioAvisos que se creó al arrancar la aplicación.",
    "servicio_de_emergencias": "Dependencia de FastAPI: entrega el ServicioEmergencias creado al arrancar.",
    "servicio_de_recursos": "Dependencia de FastAPI: entrega el ServicioRecursos creado al arrancar.",
    "usuario_actual": "Lee el encabezado Authorization, verifica la firma del token con Keycloak y arma el Usuario (id y perfil). Sin token o con token inválido: 401.",
    "requiere.<locals>.verificar": "La función que armó requiere(Perfil...): controla que el perfil del usuario sea uno de los permitidos para esta ruta. Si no, 403.",
    "VerificadorKeycloak.verificar": "Verifica la firma del token con las claves públicas de Keycloak y que no esté vencido; devuelve los datos que trae adentro.",
    "Usuario.desde_token": "Con los datos del token arma el Usuario: su nombre y su único perfil.",
    "Usuario.tiene_alguno_de": "Responde si el perfil del usuario está entre los permitidos.",
    # routers
    "Router.registrar": "Método del router de avisos para POST /avisos: convierte el JSON a objetos del dominio y llama al servicio.",
    "Router.agregar_nota": "Método del router para POST /avisos/{id}/notas: toma el autor del token y el texto del JSON.",
    "Router.aceptar": "Método del router para POST /avisos/{id}/aceptacion: pasa tipo y gravedad confirmados al servicio.",
    "Router.crear_mision": "Método del router para POST /emergencias/{id}/misiones.",
    "Router.cambiar_condicion": "Método del router para PUT /unidades/{id}/condicion.",
    "Router.asignar": "Método del router para POST …/misiones/{id}/asignacion: la unidad viene en el JSON.",
    "Router.retirar_personal": "Método del router para DELETE /unidades/{id}/personal/{persona}.",
    "Router.iniciar": "Método del router para POST …/misiones/{id}/inicio (jefe de unidad).",
    "Router.registrar_novedad": "Método del router para POST …/misiones/{id}/novedades.",
    "Router.finalizar": "Método del router para POST …/misiones/{id}/finalizacion.",
    "Router.cerrar": "Método del router para POST /emergencias/{id}/cierre (supervisor).",
    # DTO
    "UbicacionDTO.a_dominio": "Convierte la ubicación del JSON en un objeto Ubicacion del dominio.",
    "GravedadDTO.a_dominio": "Convierte el texto «media» en Gravedad.MEDIA (el Enum del dominio).",
    "AvisoDetalle.desde_dominio": "Convierte el Aviso en el JSON de respuesta.",
    "NotaDetalle.desde_dominio": "Convierte la Nota en el JSON de respuesta.",
    "EmergenciaDetalle.desde_dominio": "Convierte la Emergencia en el JSON de respuesta.",
    "MisionDetalle.desde_dominio": "Convierte la foto de la misión (VistaMision) en el JSON de respuesta.",
    "UnidadDetalle.desde_dominio": "Convierte la Unidad en el JSON de respuesta.",
    # servicios
    "ServicioAvisos.registrar": "Caso de uso: crea el Aviso con la hora del reloj y lo guarda en el repositorio.",
    "ServicioAvisos.obtener": "Busca el aviso en el repositorio; si no existe lanza AvisoNoEncontrado (404).",
    "ServicioAvisos.agregar_nota": "Caso de uso: busca el aviso, le pide al dominio agregar la nota y lo guarda.",
    "ServicioAvisos.aceptar": "Caso de uso: busca el aviso, le pide al dominio aceptarlo y guarda la emergencia nueva y el aviso.",
    "ServicioEmergencias.crear_mision": "Caso de uso: crea la misión con la fábrica, carga la emergencia, le pide agregarla y guarda.",
    "ServicioEmergencias._obtener": "Busca la emergencia en el repositorio (con la flota cargada); si no existe, 404.",
    "ServicioEmergencias._guardar": "Guarda las unidades de la flota y la emergencia.",
    "ServicioEmergencias._vista": "Busca la foto de la misión para devolverla.",
    "ServicioEmergencias.asignar": "Caso de uso: carga flota y emergencia, busca la unidad y le pide a la emergencia asignar la misión.",
    "ServicioEmergencias.iniciar": "Caso de uso: carga y le pide a la emergencia iniciar la misión con el jefe del token.",
    "ServicioEmergencias.registrar_novedad": "Caso de uso: carga y le pide a la emergencia registrar la novedad.",
    "ServicioEmergencias.finalizar": "Caso de uso: carga y le pide a la emergencia finalizar la misión; guarda la unidad liberada.",
    "ServicioEmergencias.cerrar": "Caso de uso: carga la emergencia, le pide cerrarse y la guarda.",
    "ServicioRecursos.cambiar_condicion": "Caso de uso: carga la flota, busca la unidad, le pide el cambio y la guarda.",
    "ServicioRecursos.retirar_personal": "Caso de uso: carga la flota, busca la unidad y le pide retirar a la persona.",
    # repositorios y esquemas
    "RepositorioAvisosMongo.guardar": "Guarda el aviso en la colección avisos (replace_one con upsert).",
    "RepositorioEmergenciasMongo.guardar": "Guarda la emergencia, con sus misiones adentro, en la colección emergencias.",
    "RepositorioFlotaMongo.cargar": "Lee las colecciones bases y unidades y rearma la Flota.",
    "RepositorioFlotaMongo.guardar_unidad": "Guarda una unidad en la colección unidades.",
    "a_documento": "Esquema: traduce el objeto del dominio al documento que se guarda en Mongo.",
    "unidad_a_documento": "Esquema: traduce la Unidad a documento de Mongo.",
    # errores
    "_conflicto": "Manejador de errores: convierte la excepción en una respuesta 409 (choca con el estado).",
    "_dato_invalido": "Manejador de errores: convierte la excepción en una respuesta 422 (dato que viola una regla).",
    "_prohibido": "Manejador de errores: convierte la excepción en una respuesta 403 (no le corresponde).",
    "_respuesta": "Arma el JSON del error: el mensaje y el nombre de la excepción.",
    # dominio: valores
    "hay_texto": "Valida que un texto no esté vacío ni sea solo espacios.",
    "es_entero_positivo": "Valida que el valor sea un entero mayor que cero.",
    "Catalogo.contiene": "Valida que el valor pertenezca al catálogo (Enum).",
    "Registro.__init__": "Crea un registro del historial: quién, cuándo, qué operación y sobre qué recursos.",
    # aviso
    "Aviso.__init__": "Constructor del Aviso: valida los datos, le pone id y lo crea pendiente con su primer registro.",
    "_validar_datos": "Valida reportante, ubicación, tipo, gravedad, descripción y fecha del aviso.",
    "Aviso.agregar_nota": "Regla de negocio: solo un aviso pendiente y solo su reportante pueden agregar notas.",
    "_Pendiente.permitir_nota": "El estado pendiente permite la nota (no hace nada).",
    "Nota.__init__": "Crea la Nota y valida autor, texto y fecha.",
    "Aviso.aceptar": "Regla de negocio: el estado decide si se puede aceptar; si sí, crea la Emergencia.",
    "_Pendiente.aceptar": "El estado pendiente permite aceptar: devuelve el estado siguiente, _Aceptado.",
    "_Aceptado.aceptar": "El estado aceptado NO permite aceptar otra vez: lanza AvisoNoPendiente.",
    "Emergencia.__init__": "Constructor de la Emergencia: valida los datos y la crea abierta con su primer registro.",
    # emergencia y misión
    "crear_mision": "Fábrica: elige la clase de misión según el tipo («rescate» → Rescate) sin if.",
    "Mision.crear": "Crea la misión de la clase elegida (Rescate no usa cantidad de personas).",
    "Mision.__init__": "Constructor de la misión: valida el objetivo y la crea pendiente y sin unidad.",
    "Evacuacion.crear": "Evacuación redefine crear(): ella SÍ usa la cantidad de personas.",
    "Evacuacion.__init__": "Constructor de Evacuación: exige una cantidad de personas entera y positiva.",
    "Emergencia.crear_mision": "Regla de negocio: emergencia abierta y tipo de misión admitido para su situación.",
    "_Abierta.permitir_modificaciones": "La emergencia abierta admite cambios (no hace nada).",
    "Mision.verificar_situacion": "Verifica que la misión esté admitida para la situación de la emergencia.",
    "Emergencia.asignar_mision": "Regla de negocio: emergencia abierta; busca la misión y le delega la asignación.",
    "Emergencia._buscar_mision": "Busca la misión dentro de la emergencia; si no está, 404.",
    "Mision.asignar": "Pide el estado siguiente, le pide a la unidad que se comprometa y recién ahí cambia.",
    "_Pendiente.asignar": "Una misión pendiente puede asignarse: devuelve _Asignada.",
    "Unidad.comprometer": "La unidad verifica si puede hacer la misión (condición, libre, vehículo, personal, equipo) y se reserva.",
    "_EnMantenimiento.verificar_habilitada": "La unidad en mantenimiento no recibe misiones: lanza UnidadNoHabilitada.",
    "_Habilitada.verificar_habilitada": "La unidad habilitada puede recibir misiones (no hace nada).",
    "Vehiculo.verificar_operativo": "Verifica que el vehículo esté operativo.",
    "Rescate.verificar_vehiculo": "Rescate le pregunta al vehículo: llama a vehiculo.verificar_rescate().",
    "Vehiculo.verificar_rescate": "Versión de la BASE: un vehículo que no redefine este método no sirve para rescatar; lanza.",
    "VehiculoRescate.verificar_rescate": "Versión de VehiculoRescate: pass, sirve para rescatar.",
    "Mision.verificar_personal": "Verifica que haya personas distintas para cubrir todos los puestos.",
    "existe_distribucion": "Busca una forma de repartir las personas en los puestos sin repetir a nadie.",
    "Rescate.verificar_equipamiento": "Rescate exige un equipo de rescate operativo.",
    "Mision._exigir_equipo": "Le pregunta a la unidad si tiene un equipo de esa categoría operativo.",
    "Unidad.tiene_equipo_operativo": "Recorre el equipamiento buscando uno de esa categoría que esté operativo.",
    "_ConUnidad.__init__": "Crea la asignación con unidad (Null Object con unidad real).",
    "Flota.unidad": "Busca la unidad en la flota; si no existe, 404.",
    "Unidad.cambiar_condicion_de_servicio": "Busca la clase de la condición pedida y le pasa el estado a _cambiar_condicion().",
    "Unidad._cambiar_condicion": "Verifica que la unidad no esté comprometida, registra y cambia la condición.",
    "Unidad._exigir_modificable": "Si la unidad tiene una misión, lanza UnidadComprometida (409).",
    "Unidad.retirar_personal": "Regla de negocio: no comprometida, la persona tiene que estar y no puede ser el jefe.",
    "Emergencia.iniciar_mision": "Regla de negocio: emergencia abierta; busca la misión y le delega iniciar.",
    "Mision.iniciar": "Pide el estado siguiente y exige que quien inicia sea el jefe de la unidad.",
    "_Asignada.iniciar": "Una misión asignada puede iniciarse: devuelve _EnEjecucion.",
    "_ConUnidad.exigir_jefe": "Le pide a la unidad real que verifique al jefe.",
    "Unidad.exigir_jefe": "Compara la persona con el jefe de la unidad; si no es, NoEsJefeDeLaUnidad (403).",
    "Emergencia.registrar_novedad": "Regla de negocio: emergencia abierta; registra y delega a la misión.",
    "Mision.registrar_novedad": "Exige estar en ejecución y ser el jefe; crea la Novedad.",
    "_EnEjecucion.permitir_novedad": "En ejecución se admiten novedades (no hace nada).",
    "Novedad.__init__": "Crea la Novedad y valida autor, texto y fecha.",
    "Emergencia.finalizar_mision": "Regla de negocio: emergencia abierta; delega a la misión y registra el resultado.",
    "Mision.finalizar": "Exige en ejecución y jefe; crea el Resultado y libera la unidad.",
    "_EnEjecucion.finalizar": "Una misión en ejecución puede finalizar: devuelve _Finalizada.",
    "Resultado.__init__": "Crea el Resultado y valida que esté en el catálogo y que haya tareas.",
    "_ConUnidad.liberar": "Le pide a la unidad real que se libere de esta misión.",
    "Unidad.liberar": "La unidad queda sin misión: vuelve a estar disponible.",
    "Emergencia.cerrar": "Le pregunta al estado si se puede cerrar con estas misiones.",
    "_Abierta.cerrar": "Exige todas las misiones concluidas y al menos una exitosa; devuelve _Cerrada.",
    "Mision.verificar_concluida": "Le pregunta a su estado si está concluida.",
    "_Finalizada.verificar_concluida": "Una misión finalizada está concluida (no hace nada).",
    "Mision.es_exitosa": "Le pregunta a su estado si fue exitosa.",
    "_Finalizada.es_exitosa": "Finalizada y con resultado satisfactorio: es exitosa.",
}

# Al pasar a otra capa: el relato de por dónde va el dato.
ENTRADA_A_CAPA = {
    "app": "El pedido llegó al backend, pero todavía no entramos al router: antes, FastAPI levanta lo que el router va a necesitar.",
    "seguridad": "Ya tenemos el servicio. Ahora entra la seguridad: averiguar quién manda el pedido y si tiene permiso.",
    "router": "Pasamos los controles: ahora sí entramos al router, el método que atiende esta ruta. El JSON ya llega validado.",
    "dto": "Hacemos una parada para convertir: del JSON (DTO) pasamos a objetos del dominio, o al revés.",
    "servicio": "El router no decide nada: le pasa el trabajo al servicio, que organiza el caso de uso.",
    "dominio": "El servicio le pide la operación al dominio. Acá están las reglas: es el corazón del sistema.",
    "repositorio": "El dominio aceptó el cambio: ahora hay que guardarlo. Vamos al repositorio, que habla con MongoDB.",
    "esquema": "El esquema traduce entre el objeto del dominio y el documento de Mongo (al guardar, o al leer).",
    "errores": "Algo no cumplió una regla: el dominio lanzó una excepción. Nadie la atrapa en el camino, así que FastAPI la lleva a su manejador, que arma la respuesta de error.",
}

# En el arranque (S0) las capas se recorren por otro motivo: se CREAN, no atienden un pedido.
ENTRADA_ARRANQUE = {
    "app": "Volvemos a main.py, que sigue armando la aplicación.",
    "router": "Se crea el router: cada ruta queda registrada con el método que la va a atender.",
    "errores": "Se registran los manejadores de errores: qué responde cada excepción del dominio.",
    "repositorio": "Se crean los repositorios: cada uno toma su colección de Mongo. Todavía no se lee ni se escribe nada.",
    "servicio": "Se crea el servicio y recibe sus repositorios y el reloj (inyección por constructor).",
}

# Condiciones previas: lo que FastAPI resuelve ANTES de ejecutar el método del router.
# {usuario} y {perfil} se completan con los datos del pedido.
CONDICION = {
    "servicio_de_avisos": ["Levantamos el servicio",
        "Se llama a servicio_de_avisos(), que solo hace return request.app.state.servicio_avisos: saca de la "
        "aplicación un objeto que ya existe. No toca la base. Ese objeto lo creó main.py UNA vez, al arrancar el "
        "servidor (recorrido S0): ServicioAvisos(repos.avisos, repos.emergencias, reloj), con el repositorio de avisos, el de "
        "emergencias y el reloj adentro. Es el que coordina los casos de uso de los avisos (registrar, agregar "
        "nota, descartar, aceptar); más adelante el router le va a pasar el trabajo a él."],
    "servicio_de_emergencias": ["Levantamos el servicio",
        "Se llama a servicio_de_emergencias(), que saca de app.state el ServicioEmergencias creado al arrancar "
        "(con el repositorio de emergencias, la flota y el reloj). No toca la base. Ese servicio se "
        "encarga de los casos de uso de emergencias y misiones: crear, asignar, iniciar, registrar novedades, "
        "finalizar y cerrar. Más adelante el router le va a pasar el trabajo a él."],
    "servicio_de_recursos": ["Levantamos el servicio",
        "Se llama a servicio_de_recursos(), que saca de app.state el ServicioRecursos creado al arrancar (con el "
        "repositorio de la flota y el reloj). No toca la base. Ese servicio se encarga "
        "de las bases y las unidades: su personal, vehículo, equipo y condición. Más adelante el router le va a "
        "pasar el trabajo a él."],
    "usuario_actual": ["Averiguamos quién manda el pedido",
        "Se llama a usuario_actual(), que toma el token del encabezado y le pregunta a Keycloak si es auténtico y "
        "sigue vigente. Es como el login: si está todo bien, nos queda el objeto Usuario(id='{usuario}', "
        "perfil={perfil}). Si no hay token o es falso, la historia termina acá con un 401."],
    "requiere.<locals>.verificar": ["Revisamos si tiene permiso",
        "Se llama a verificar(), que compara su perfil ({perfil}) con los perfiles que permite esta ruta. Si no "
        "coincide, termina con un 403 y nunca llegamos al router."],
}

# «Levantamos el servicio»: qué hace la función, qué retorna y de qué línea del arranque sale.
SERVICIO = {
    "servicio_de_avisos": {
        "clase": "ServicioAvisos",
        "linea_main": "aplicacion.state.servicio_avisos = ServicioAvisos(repos.avisos, repos.emergencias, reloj)",
        "arbol": [["_avisos", "RepositorioAvisosMongo → colección «avisos»"],
                  ["_emergencias", "RepositorioEmergenciasMongo → colección «emergencias»"],
                  ["_reloj", "reloj_del_sistema (da la hora)"]],
        "area": "los avisos: registrar, agregar nota, descartar y aceptar",
        "ejemplo": "servicio.registrar(...)",
    },
    "servicio_de_emergencias": {
        "clase": "ServicioEmergencias",
        "linea_main": "aplicacion.state.servicio_emergencias = ServicioEmergencias(repos.emergencias, repos.flota, reloj)",
        "arbol": [["_emergencias", "RepositorioEmergenciasMongo → colección «emergencias»"],
                  ["_flota", "RepositorioFlotaMongo → colecciones «bases» y «unidades»"],
                  ["_reloj", "reloj_del_sistema (da la hora)"]],
        "area": "las emergencias y sus misiones: crear, asignar, iniciar, novedades, finalizar y cerrar",
        "ejemplo": "servicio.crear_mision(...)",
    },
    "servicio_de_recursos": {
        "clase": "ServicioRecursos",
        "linea_main": "aplicacion.state.servicio_recursos = ServicioRecursos(repos.flota, reloj)",
        "arbol": [["_flota", "RepositorioFlotaMongo → colecciones «bases» y «unidades»"],
                  ["_reloj", "reloj_del_sistema (da la hora)"]],
        "area": "las bases y unidades: personal, vehículo, equipo y condición",
        "ejemplo": "servicio.retirar_personal(...)",
    },
}

# Las cinco ventajas de tener un servicio por área (se muestran al entrar a servicio_de_*).
VENTAJAS_SERVICIOS = [
    "Cada uno recibe solo lo que usa: ServicioRecursos ni siquiera tiene el repositorio de avisos (bajo acoplamiento).",
    "Un cambio queda en un solo lugar: si cambia cómo se retira personal, se toca ServicioRecursos y nada más.",
    "Se prueba por separado: un test de avisos arma solo ServicioAvisos con repositorios en memoria.",
    "Es fácil de encontrar: cada carpeta (avisos/, emergencias/, recursos/) tiene su router, su servicio y su repositorio.",
    "Se crean UNA vez al arrancar y todos los pedidos comparten el mismo objeto: no se reconstruye nada en cada pedido.",
]

# El flujo completo de cada pedido: qué cambia, cómo lo hace el dominio y por dónde pasa en el servidor.
# Se muestra resumido al empezar el pedido y completo al final.
_CARGAR_EMERGENCIA = ("_obtener(): flota.cargar() lee «bases» y «unidades» y rearma la Flota; "
                      "find_one en «emergencias» → Emergencia.restaurar() con sus misiones")
FLUJO_PEDIDO = {
    "S0": {
        "cambia": ["Nada en la base: se crean los objetos que van a atender los pedidos",
                   "app.state queda con servicio_avisos, servicio_emergencias y servicio_recursos"],
        "dominio": "(el dominio no participa: todavía no hay pedidos)",
        "servidor": ["uvicorn importa app/main.py → app = crear_aplicacion()",
                     "cada Router.__init__ registra sus rutas (POST /avisos → registrar)",
                     "registrar_manejadores(): qué código HTTP responde cada error",
                     "lifespan(): conexion.conectar() con ping a Mongo",
                     "se crean los repositorios (cada uno toma su colección)",
                     "_instalar_servicios(): ServicioAvisos(...), ServicioEmergencias(...), ServicioRecursos(...)",
                     "yield: el servidor queda esperando pedidos"],
    },
    "A1": {
        "cambia": ["No existía → nace un Aviso en estado PENDIENTE (_Pendiente)",
                   "Mongo: avisos 0 → 1"],
        "dominio": "aviso = Aviso(reportante, ubicacion, tipo, gravedad, descripcion, fecha)\n"
                   "  # el constructor: _validar_datos(...)  → si algo falta, 422\n"
                   "  # self._estado = _Pendiente()          → nace pendiente\n"
                   "  # self._notas = []  · self._descarte = None\n"
                   "  # self._registros = [Registro(AVISO_REGISTRADO)]",
        "servidor": ["POST /avisos con el JSON y el token del hospital",
                     "servicio_de_avisos() → usuario_actual() → verificar(): perfil reportante",
                     "Router.registrar(): convierte el JSON (DTO) a objetos del dominio",
                     "ServicioAvisos.registrar(): crea el Aviso con la hora del reloj",
                     "RepositorioAvisosMongo.guardar(): a_documento() → replace_one en «avisos»",
                     "AvisoDetalle.desde_dominio() → 201 con el aviso"],
    },
    "A2": {
        "cambia": ["El aviso sigue PENDIENTE; su lista de notas pasa de 0 a 1",
                   "Mongo: se reemplaza el documento del aviso (avisos sigue en 1)"],
        "dominio": "self._estado.permitir_nota()        # _Pendiente: pass → se permite\n"
                   "if autor_id != self._reportante_id:  # solo su reportante → si no, 403\n"
                   "nota = Nota(autor_id, texto, fecha) # valida el texto\n"
                   "self._notas.append(nota)\n"
                   "self._registros.append(Registro(NOTA_AGREGADA))",
        "servidor": ["POST /avisos/{id}/notas (reportante)",
                     "Router.agregar_nota(): el autor sale del token",
                     "ServicioAvisos.obtener(): find_one en «avisos» → desde_documento() → Aviso.restaurar() "
                     "(el aviso vuelve a ser objeto, con estado _Pendiente)",
                     "aviso.agregar_nota(...)",
                     "RepositorioAvisosMongo.guardar() → replace_one en «avisos»",
                     "NotaDetalle → 201"],
    },
    "A3": {
        "cambia": ["El aviso pasa de PENDIENTE (_Pendiente) a ACEPTADO (_Aceptado). Sigue siendo un aviso",
                   "Nace un objeto NUEVO y distinto: la Emergencia, en estado ABIERTA (_Abierta), con el aviso_id de su origen",
                   "Mongo: emergencias 0 → 1 y el aviso se reescribe con estado «aceptado»"],
        "dominio": "estado_siguiente = self._estado.aceptar()   # 1. _Pendiente devuelve _Aceptado()\n"
                   "emergencia = Emergencia(self._id, ...)       # 2. el aviso CREA la emergencia (_Abierta)\n"
                   "registro = Registro(AVISO_ACEPTADO, ...)\n"
                   "self._estado = estado_siguiente               # 3. recién ahora cambia el aviso\n"
                   "self._registros.append(registro)\n"
                   "return emergencia                             # la devuelve, no la guarda (dependencia)",
        "servidor": ["POST /avisos/{id}/aceptacion (operador)",
                     "Router.aceptar(): «alta» → Gravedad.ALTA",
                     "ServicioAvisos.aceptar() → obtener(): find_one en «avisos» → Aviso.restaurar()",
                     "aviso.aceptar(...) → devuelve la Emergencia",
                     "RepositorioEmergenciasMongo.guardar() → replace_one en «emergencias» (nace el documento)",
                     "RepositorioAvisosMongo.guardar() → replace_one en «avisos» (estado «aceptado»)",
                     "EmergenciaDetalle → 201 con la emergencia"],
    },
    "A4": {
        "cambia": ["Nada. El aviso ya está ACEPTADO y no se acepta dos veces"],
        "dominio": "estado_siguiente = self._estado.aceptar()\n"
                   "# ahora el estado es _Aceptado: _Aceptado.aceptar() lanza AvisoNoPendiente\n"
                   "# la Emergencia NO se crea y el aviso NO cambia",
        "servidor": ["POST /avisos/{id}/aceptacion otra vez",
                     "ServicioAvisos.aceptar() → obtener() → Aviso.restaurar() con estado _Aceptado",
                     "aviso.aceptar() lanza AvisoNoPendiente: no se llega a guardar nada",
                     "la excepción sube hasta el manejador _conflicto → 409"],
    },
    "B1": {
        "cambia": ["Nace una Misión de tipo Rescate, PENDIENTE (_Pendiente) y sin unidad (_SinUnidad)",
                   "Queda DENTRO de la emergencia (composición): emergencia._misiones[id] = mision",
                   "Mongo: la emergencia se reescribe con la misión adentro (emergencias sigue en 1)"],
        "dominio": "mision = crear_mision(\"rescate\", objetivo, None)  # fábrica: «rescate» → clase Rescate\n"
                   "emergencia.crear_mision(mision, operador, fecha):\n"
                   "    self._estado.permitir_modificaciones()       # _Abierta: pass\n"
                   "    mision.verificar_situacion(self._tipo)        # rescate se admite en incendio\n"
                   "    self._misiones[mision.id] = mision\n"
                   "    self._registros.append(Registro(MISION_CREADA))",
        "servidor": ["POST /emergencias/{id}/misiones (operador)",
                     "Router.crear_mision() → ServicioEmergencias.crear_mision()",
                     "crear_mision() (fábrica) crea el Rescate",
                     _CARGAR_EMERGENCIA,
                     "emergencia.crear_mision(...)",
                     "_guardar(): replace_one de las unidades y de la emergencia",
                     "MisionDetalle → 201"],
    },
    "B2": {
        "cambia": ["Nada. La misión nunca llega a existir"],
        "dominio": "crear_mision(\"evacuacion\", objetivo, None)\n"
                   "  → Evacuacion.crear(...) → Evacuacion.__init__(...)\n"
                   "      if not es_entero_positivo(cantidad_personas):\n"
                   "          raise MisionInvalida(...)   # falta la cantidad de personas",
        "servidor": ["POST /emergencias/{id}/misiones con tipo «evacuacion» sin cantidad",
                     "ServicioEmergencias.crear_mision(): la fábrica falla en la PRIMERA línea",
                     "ni siquiera se carga la emergencia: no se toca la base",
                     "manejador _dato_invalido → 422"],
    },
    "C0": {
        "cambia": ["U-rescate-2 pasa de HABILITADA (_Habilitada) a EN MANTENIMIENTO (_EnMantenimiento)",
                   "Mongo: se reescribe el documento de esa unidad"],
        "dominio": "unidad.cambiar_condicion_de_servicio(\"en_mantenimiento\", ...)\n"
                   "  → _CLASE_DE_CONDICION[condicion]()        # el nombre → _EnMantenimiento()\n"
                   "  → _cambiar_condicion(...):\n"
                   "        self._exigir_modificable()           # no puede estar comprometida\n"
                   "        self._registros.append(Registro(UNIDAD_CONDICION_CAMBIADA))\n"
                   "        self._condicion = condicion_nueva",
        "servidor": ["PUT /unidades/U-rescate-2/condicion (responsable de recursos)",
                     "Router.cambiar_condicion() → ServicioRecursos.cambiar_condicion()",
                     "flota.cargar() → flota.unidad(\"U-rescate-2\")",
                     "unidad.cambiar_condicion_de_servicio(...)",
                     "RepositorioFlotaMongo.guardar_unidad() → replace_one en «unidades»",
                     "UnidadDetalle → 200"],
    },
    "C1": {
        "cambia": ["Nada. La misión sigue PENDIENTE y la unidad sigue libre"],
        "dominio": "emergencia.asignar_mision(...) → mision.asignar(unidad):\n"
                   "    estado_siguiente = self._estado.asignar()   # _Pendiente → _Asignada (todavía no se aplica)\n"
                   "    unidad.comprometer(self):\n"
                   "        self._condicion.verificar_habilitada()  # _EnMantenimiento lanza UnidadNoHabilitada",
        "servidor": ["POST …/misiones/{id}/asignacion con U-rescate-2",
                     "ServicioEmergencias.asignar(): " + _CARGAR_EMERGENCIA,
                     "falla el primer control de comprometer(): no se guarda nada",
                     "manejador _conflicto → 409"],
    },
    "C2": {
        "cambia": ["Nada. La ambulancia no sirve para un rescate"],
        "dominio": "unidad.comprometer(mision):\n"
                   "    mision.verificar_vehiculo(self._vehiculo)\n"
                   "      → Rescate.verificar_vehiculo(): vehiculo.verificar_rescate()\n"
                   "      → Ambulancia NO redefine verificar_rescate(): corre el de Vehiculo\n"
                   "      → lanza VehiculoIncompatible        # polimorfismo: sin un solo if",
        "servidor": ["POST …/misiones/{id}/asignacion con U-ambulancia-1",
                     "ServicioEmergencias.asignar() → emergencia.asignar_mision() → mision.asignar() → unidad.comprometer()",
                     "se rechaza en el doble despacho: no se guarda nada",
                     "manejador _conflicto → 409"],
    },
    "C3": {
        "cambia": ["La misión pasa de PENDIENTE a ASIGNADA (_Asignada) y de _SinUnidad a _ConUnidad(U-rescate-1)",
                   "U-rescate-1 queda COMPROMETIDA: unidad._mision_id = id de la misión",
                   "Mongo: se reescriben la unidad y la emergencia"],
        "dominio": "mision.asignar(unidad):\n"
                   "    estado_siguiente = self._estado.asignar()  # 1. _Pendiente devuelve _Asignada()\n"
                   "    unidad.comprometer(self):                  # 2. la unidad verifica todo\n"
                   "        verificar_habilitada() · libre · vehículo operativo\n"
                   "        mision.verificar_vehiculo / verificar_personal / verificar_equipamiento\n"
                   "        self._mision_id = mision.id            #    y se reserva\n"
                   "    self._asignacion = _ConUnidad(unidad)\n"
                   "    self._estado = estado_siguiente             # 3. recién ahora cambia la misión",
        "servidor": ["POST …/misiones/{id}/asignacion con U-rescate-1",
                     "ServicioEmergencias.asignar(): " + _CARGAR_EMERGENCIA,
                     "flota.unidad(\"U-rescate-1\") → emergencia.asignar_mision(...)",
                     "_guardar(): replace_one en «unidades» (comprometida) y en «emergencias»",
                     "MisionDetalle → 200"],
    },
    "C4": {
        "cambia": ["Nada. Una unidad comprometida no se modifica"],
        "dominio": "unidad.retirar_personal(\"carla\", ...):\n"
                   "    self._exigir_modificable()   # tiene misión → lanza UnidadComprometida",
        "servidor": ["DELETE /unidades/U-rescate-1/personal/carla (responsable de recursos)",
                     "ServicioRecursos.retirar_personal(): flota.cargar() → flota.unidad(...)",
                     "unidad.retirar_personal() lanza: no se guarda nada",
                     "manejador _conflicto → 409"],
    },
    "D1": {
        "cambia": ["Nada. Diego tiene el perfil correcto, pero no es el jefe de ESA unidad"],
        "dominio": "mision.iniciar(\"diego\"):\n"
                   "    estado_siguiente = self._estado.iniciar()     # _Asignada → _EnEjecucion (no se aplica)\n"
                   "    self._asignacion.exigir_jefe(\"diego\")         # _ConUnidad → unidad.exigir_jefe()\n"
                   "        # el jefe de U-rescate-1 es ana → NoEsJefeDeLaUnidad",
        "servidor": ["POST …/misiones/{id}/inicio con el token de diego",
                     "verificar(): perfil jefe_unidad → pasa (primer nivel)",
                     "ServicioEmergencias.iniciar() → emergencia.iniciar_mision() → mision.iniciar()",
                     "el dominio rechaza (segundo nivel): manejador _prohibido → 403"],
    },
    "D2": {
        "cambia": ["La misión pasa de ASIGNADA (_Asignada) a EN EJECUCIÓN (_EnEjecucion)",
                   "Mongo: se reescribe la emergencia"],
        "dominio": "emergencia.iniciar_mision(...):\n"
                   "    self._estado.permitir_modificaciones()   # _Abierta\n"
                   "    mision.iniciar(\"ana\"):\n"
                   "        estado_siguiente = self._estado.iniciar()  # _Asignada devuelve _EnEjecucion()\n"
                   "        self._asignacion.exigir_jefe(\"ana\")       # es la jefa → pasa\n"
                   "        self._estado = estado_siguiente\n"
                   "    self._registros.append(Registro(MISION_INICIADA))",
        "servidor": ["POST …/misiones/{id}/inicio con el token de ana",
                     "ServicioEmergencias.iniciar(): " + _CARGAR_EMERGENCIA,
                     "emergencia.iniciar_mision(...)",
                     "_guardar(): replace_one en «unidades» y «emergencias»",
                     "MisionDetalle → 200"],
    },
    "D3": {
        "cambia": ["La misión sigue EN EJECUCIÓN; su lista de novedades pasa de 0 a 1",
                   "Mongo: se reescribe la emergencia"],
        "dominio": "mision.registrar_novedad(\"ana\", texto, fecha):\n"
                   "    self._estado.permitir_novedad()      # _EnEjecucion: pass\n"
                   "    self._asignacion.exigir_jefe(\"ana\")\n"
                   "    self._novedades.append(Novedad(...))",
        "servidor": ["POST …/misiones/{id}/novedades (ana)",
                     "ServicioEmergencias.registrar_novedad() → emergencia.registrar_novedad() → mision.registrar_novedad()",
                     "_guardar() → MisionDetalle → 201"],
    },
    "D4": {
        "cambia": ["La misión pasa de EN EJECUCIÓN a FINALIZADA (_Finalizada), con su Resultado",
                   "U-rescate-1 queda LIBRE otra vez: unidad._mision_id = None",
                   "Mongo: se reescriben la unidad y la emergencia"],
        "dominio": "mision.finalizar(\"ana\", resultado, tareas, fecha):\n"
                   "    estado_siguiente = self._estado.finalizar()  # _EnEjecucion devuelve _Finalizada()\n"
                   "    self._asignacion.exigir_jefe(\"ana\")\n"
                   "    resultado_final = Resultado(resultado, tareas, fecha)\n"
                   "    self._asignacion.liberar(self._id)          # _ConUnidad → unidad.liberar()\n"
                   "    self._resultado = resultado_final\n"
                   "    self._estado = estado_siguiente",
        "servidor": ["POST …/misiones/{id}/finalizacion (ana)",
                     "ServicioEmergencias.finalizar(): " + _CARGAR_EMERGENCIA,
                     "emergencia.finalizar_mision(...) → registra MISION_FINALIZADA",
                     "_guardar(): replace_one en «unidades» (liberada) y «emergencias»",
                     "MisionDetalle → 200"],
    },
    "D5": {
        "cambia": ["La emergencia pasa de ABIERTA (_Abierta) a CERRADA (_Cerrada)",
                   "Desde ahora no admite cambios: cualquier operación da 409",
                   "Mongo: se reescribe la emergencia"],
        "dominio": "emergencia.cerrar(supervisor, fecha):\n"
                   "    estado_siguiente = self._estado.cerrar(misiones):  # _Abierta.cerrar()\n"
                   "        for mision: mision.verificar_concluida()  # todas finalizadas o canceladas\n"
                   "        alguna mision.es_exitosa()                  # al menos una satisfactoria\n"
                   "        return _Cerrada()\n"
                   "    self._estado = estado_siguiente\n"
                   "    self._registros.append(Registro(EMERGENCIA_CERRADA))",
        "servidor": ["POST /emergencias/{id}/cierre (supervisor)",
                     "ServicioEmergencias.cerrar(): " + _CARGAR_EMERGENCIA,
                     "emergencia.cerrar(...)",
                     "RepositorioEmergenciasMongo.guardar(): replace_one en «emergencias» (solo la emergencia)",
                     "EmergenciaDetalle → 200"],
    },
}

# Entradas especiales a una capa (según la función a la que se entra).
ENTRADA_ESPECIAL = {
    "ServicioAvisos.obtener": "Antes de operar, el servicio necesita el aviso: va a buscarlo.",
    "RepositorioAvisosMongo.obtener": "Vamos al repositorio, pero esta vez a LEER: el aviso está guardado en Mongo.",
    "Aviso.restaurar": "El documento vuelve a ser un objeto del dominio: restaurar() lo rearma con su estado.",
}
