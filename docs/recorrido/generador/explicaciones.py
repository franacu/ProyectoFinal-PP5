"""Textos del reproductor: qué es cada pedido, cómo se encadenan y qué hace cada función que se ejecuta."""

# Cómo se relacionan los pedidos de cada etapa (se muestra arriba de la lista de pedidos).
ENCADENAN = {
    "aviso": "Son cuatro pedidos HTTP DISTINTOS, uno después del otro y sobre el MISMO aviso. No pasan a la vez: "
             "cada uno es un POST independiente con su propio token. A1 crea el aviso (queda pendiente) → A2 el "
             "mismo reportante le agrega una nota → A3 el operador lo acepta y nace la emergencia → A4 el operador "
             "intenta aceptarlo otra vez y el estado lo rechaza (409).",
    "mision": "Dos pedidos del operador sobre la emergencia que nació en A3. B1 crea una misión de rescate (201). "
              "B2 intenta crear una evacuación sin decir cuántas personas: el dominio la rechaza (422) y no se guarda nada.",
    "asignacion": "Cinco pedidos en orden. C0: el responsable de recursos pone U-rescate-2 en mantenimiento. "
                  "Después el operador intenta asignar la misión de B1: C1 con esa unidad (rechazada: está en "
                  "mantenimiento), C2 con una ambulancia (rechazada: no sirve para rescatar) y C3 con U-rescate-1 "
                  "(aceptada: queda comprometida). C4: con la unidad comprometida, el responsable intenta retirar a "
                  "Carla y se rechaza (409).",
    "ejecucion": "Cinco pedidos sobre la misión ya asignada a U-rescate-1, cuya jefa es Ana. D1: Diego (jefe de OTRA "
                 "unidad) intenta iniciarla → 403. D2: Ana la inicia. D3: Ana registra una novedad. D4: Ana la "
                 "finaliza y la unidad queda libre. D5: el supervisor cierra la emergencia.",
}

# Qué pide cada pedido, en palabras.
INTENCION = {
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
    # dependencias y seguridad
    "servicio_de_avisos": "Dependencia de FastAPI: entrega el ServicioAvisos que se creó al arrancar la aplicación.",
    "servicio_de_emergencias": "Dependencia de FastAPI: entrega el ServicioEmergencias creado al arrancar.",
    "servicio_de_recursos": "Dependencia de FastAPI: entrega el ServicioRecursos creado al arrancar.",
    "usuario_actual": "Lee el encabezado Authorization, verifica la firma del token con Keycloak y arma el Usuario (id y perfil). Sin token o con token inválido: 401.",
    "requiere.<locals>.verificar": "La función que armó requiere(Perfil...): controla que el perfil del usuario sea uno de los permitidos para esta ruta. Si no, 403.",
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

# Al pasar a otra capa: por qué se llega ahí.
ENTRADA_A_CAPA = {
    "app": "FastAPI resuelve las dependencias (Depends) que declaró el método del router: entrega el servicio.",
    "seguridad": "Antes de ejecutar el método del router, FastAPI corre la seguridad: verifica el token y el perfil.",
    "router": "Pasó la seguridad. FastAPI llama al método del router que atiende esta ruta, con el JSON ya validado por Pydantic.",
    "dto": "Conversión entre el JSON (DTO de Pydantic) y los objetos del dominio.",
    "servicio": "El router le delega el caso de uso al servicio.",
    "dominio": "El servicio le pide la operación al dominio, donde están las reglas de negocio.",
    "repositorio": "El dominio aceptó: el servicio guarda con el repositorio, que habla con MongoDB.",
    "esquema": "El esquema traduce el objeto del dominio a documento de Mongo.",
    "errores": "El dominio lanzó una excepción. Nadie la atrapó en el camino, así que FastAPI busca su manejador y arma la respuesta de error.",
}
