"""«Dónde se usa» de las fichas de métodos: el camino completo del pedido, capa por capa.

Cada paso dice QUÉ HACE esa capa, así se ve la diferencia entre el router, el servicio y el dominio.
El último paso es el método de la ficha.
"""

ROUTER = "Capa HTTP"
SERVICIO = "Caso de uso"
DOMINIO = "Regla de negocio"

CAMINOS = {
    "aviso-agregar-nota": [
        ["POST /avisos/{aviso_id}/notas",
         "El pedido del reportante: el aviso va en la ruta, el texto en el JSON y quién es, en el token."],
        ["Router.agregar_nota()",
         f"{ROUTER}. requiere(REPORTANTE) controla el perfil; Pydantic valida el JSON (NotaCrear); "
         "toma el autor del token y llama al servicio. Al volver, convierte la Nota en JSON (NotaDetalle, 201). "
         "No decide ninguna regla."],
        ["ServicioAvisos.agregar_nota()",
         f"{SERVICIO}. Busca el aviso en el repositorio (404 si no existe), pone la fecha con el reloj, "
         "le pide la operación al dominio y, si no lanzó, guarda el aviso. No sabe de HTTP."],
        ["aviso.agregar_nota()",
         f"{DOMINIO}. Verifica estado pendiente, mismo autor y texto válido, y recién ahí agrega la nota. "
         "No sabe de HTTP ni de Mongo."],
    ],
    "aviso-descartar": [
        ["POST /avisos/{aviso_id}/descarte", "El pedido del operador, con la justificación en el JSON."],
        ["Router.descartar()",
         f"{ROUTER}. requiere(OPERADOR); valida DescarteCrear; el operador sale del token. "
         "Devuelve el aviso como JSON (AvisoDetalle)."],
        ["ServicioAvisos.descartar()",
         f"{SERVICIO}. Busca el aviso (404), pone la fecha, llama al dominio y guarda."],
        ["aviso.descartar()",
         f"{DOMINIO}. Solo un aviso pendiente se descarta y la justificación es obligatoria."],
    ],
    "aviso-aceptar": [
        ["POST /avisos/{aviso_id}/aceptacion", "El pedido del operador, con el tipo y la gravedad confirmados."],
        ["Router.aceptar()",
         f"{ROUTER}. requiere(OPERADOR); valida AceptacionCrear y convierte la gravedad de texto («alta») "
         "al Enum del dominio. Devuelve la emergencia creada (EmergenciaDetalle, 201)."],
        ["ServicioAvisos.aceptar()",
         f"{SERVICIO}. Busca el aviso, pone la fecha, llama al dominio y guarda DOS cosas: la emergencia "
         "nueva (repositorio de emergencias) y el aviso aceptado."],
        ["aviso.aceptar()",
         f"{DOMINIO}. Verifica que esté pendiente, crea la Emergencia y pasa el aviso a aceptado."],
    ],
    "emergencia-crear-mision": [
        ["POST /emergencias/{emergencia_id}/misiones", "El pedido del operador: tipo, objetivo y, si es evacuación, la cantidad de personas."],
        ["Router.crear_mision()",
         f"{ROUTER}. requiere(OPERADOR); valida MisionCrear. Devuelve la misión creada (MisionDetalle, 201)."],
        ["ServicioEmergencias.crear_mision()",
         f"{SERVICIO}. La fábrica crear_mision() crea la misión del tipo pedido; carga la flota y la "
         "emergencia (404); llama al dominio; guarda y devuelve la foto de la misión."],
        ["emergencia.crear_mision()",
         f"{DOMINIO}. La emergencia tiene que estar abierta y el tipo de misión admitido para su situación."],
    ],
    "emergencia-asignar": [
        ["POST /emergencias/{id}/misiones/{mision_id}/asignacion", "El pedido del operador, con la unidad en el JSON."],
        ["Router.asignar()", f"{ROUTER}. requiere(OPERADOR); valida AsignacionCrear (unidad_id). Devuelve MisionDetalle."],
        ["ServicioEmergencias.asignar()",
         f"{SERVICIO}. Carga la flota y la emergencia, busca la unidad en la flota (404), llama al dominio y "
         "guarda las unidades (la unidad quedó comprometida) y la emergencia."],
        ["emergencia.asignar_mision()",
         f"{DOMINIO}. Emergencia abierta, busca la misión, registra y le delega a mision.asignar(), "
         "que llama a unidad.comprometer()."],
    ],
    "emergencia-cerrar": [
        ["POST /emergencias/{emergencia_id}/cierre", "El pedido del supervisor, sin cuerpo."],
        ["Router.cerrar()", f"{ROUTER}. requiere(SUPERVISOR). Devuelve la emergencia cerrada (EmergenciaDetalle)."],
        ["ServicioEmergencias.cerrar()",
         f"{SERVICIO}. Carga la flota y la emergencia, llama al dominio y guarda solo la emergencia "
         "(cerrar no cambia unidades)."],
        ["emergencia.cerrar()",
         f"{DOMINIO}. Le pregunta a su estado: _Abierta.cerrar() exige misiones concluidas y al menos una exitosa."],
    ],
    "mision-asignar": [
        ["POST …/misiones/{mision_id}/asignacion → Router.asignar() → ServicioEmergencias.asignar()",
         "El mismo camino de «Emergencia · asignar_mision()»: HTTP, perfil, cargar y guardar."],
        ["emergencia.asignar_mision()",
         "La emergencia verifica que esté abierta, busca la misión y le delega. Es la dueña de sus misiones: "
         "nadie llama a la misión directamente."],
        ["mision.asignar()",
         f"{DOMINIO}. Pide el estado siguiente, compromete la unidad y recién ahí cambia."],
    ],
    "mision-finalizar": [
        ["POST …/misiones/{mision_id}/finalizacion", "El pedido del jefe de la unidad: resultado y tareas en el JSON."],
        ["Router.finalizar()", f"{ROUTER}. requiere(JEFE_UNIDAD); valida FinalizacionCrear. Devuelve MisionDetalle."],
        ["ServicioEmergencias.finalizar()",
         f"{SERVICIO}. Carga flota y emergencia, llama al dominio y guarda las unidades (la unidad se liberó) "
         "y la emergencia."],
        ["emergencia.finalizar_mision()",
         "La emergencia verifica que esté abierta, busca la misión, le delega y registra el resultado."],
        ["mision.finalizar()",
         f"{DOMINIO}. En ejecución, que sea el jefe de ESA unidad, resultado válido; libera la unidad."],
    ],
    "unidad-comprometer": [
        ["POST …/asignacion → Router.asignar() → ServicioEmergencias.asignar()",
         "HTTP, perfil del operador, cargar la flota y la emergencia."],
        ["emergencia.asignar_mision() → mision.asignar()",
         "La emergencia le delega a la misión; la misión le pide a la unidad que se comprometa."],
        ["unidad.comprometer(mision)",
         f"{DOMINIO}. La unidad verifica lo suyo (habilitada, libre, vehículo operativo) y le pregunta a la "
         "misión lo demás (vehículo, personal, equipo). También lo llama mision.reasignar()."],
    ],
    "unidad-retirar": [
        ["DELETE /unidades/{unidad_id}/personal/{persona_id}", "El pedido del responsable de recursos; los ids van en la ruta."],
        ["Router.retirar_personal()",
         f"{ROUTER}. requiere(RESPONSABLE_RECURSOS). Devuelve la unidad como JSON (UnidadDetalle)."],
        ["ServicioRecursos.retirar_personal()",
         f"{SERVICIO}. Carga la flota, busca la unidad (404), llama a la unidad y guarda la unidad. "
         "Va directo a la unidad (no a la Flota) porque retirar no puede duplicar a nadie."],
        ["unidad.retirar_personal()",
         f"{DOMINIO}. Unidad no comprometida, la persona tiene que estar y no puede ser el jefe."],
    ],
    "flota-incorporar": [
        ["POST /unidades/{unidad_id}/personal", "El pedido del responsable de recursos, con la persona en el JSON."],
        ["Router.incorporar_personal()",
         f"{ROUTER}. requiere(RESPONSABLE_RECURSOS); valida PersonaDTO y la convierte en Persona (a_dominio). "
         "Devuelve UnidadDetalle."],
        ["ServicioRecursos.incorporar_personal()",
         f"{SERVICIO}. Carga la flota, busca la unidad y le pide el cambio a la FLOTA (no a la unidad); "
         "después guarda la unidad."],
        ["flota.incorporar_personal()",
         f"{DOMINIO}. Verifica que la persona no esté en OTRA unidad y le delega a unidad.incorporar_personal()."],
    ],
    "distribucion": [
        ["unidad.comprometer(mision)", "Al asignar, la unidad le pasa su personal a la misión."],
        ["mision.verificar_personal(personal)", "La misión conoce sus puestos y pregunta si se pueden cubrir."],
        ["existe_distribucion(puestos, personas)",
         f"{DOMINIO}. Función pura: no modifica nada, solo responde sí o no."],
    ],
}
