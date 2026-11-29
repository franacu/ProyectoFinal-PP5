"""Casos de uso de emergencias y misiones (§2.2, §2.3, §2.5).

Cada operación sobre una misión sigue los mismos cuatro pasos:
1. cargar la flota y la emergencia (las misiones apuntan a unidades de esa flota);
2. pedirle la operación a la emergencia, que es dueña de sus misiones;
3. si el dominio la acepta, guardar las unidades y la emergencia;
4. devolver la foto de la misión.
Si el dominio rechaza (paso 2), se lanza la excepción y no se guarda nada (PV18).
"""

from app.emergencias.repository import RepositorioEmergencias
from app.internal.reloj import Reloj
from app.recursos.repository import RepositorioFlota
from dominio.catalogos import ResultadoMision, TipoMision
from dominio.emergencia import Emergencia, abiertas_por_prioridad
from dominio.errores import NoEncontrado
from dominio.fabricas import crear_mision
from dominio.flota import Flota
from dominio.mision import VistaMision


class EmergenciaNoEncontrada(NoEncontrado):
    """No hay una emergencia con ese identificador."""


class ServicioEmergencias:
    def __init__(self, emergencias: RepositorioEmergencias, flota: RepositorioFlota, reloj: Reloj) -> None:
        self._emergencias = emergencias
        self._flota = flota
        self._reloj = reloj

    # ── Consultas ──────────────────────────────────────────────

    def abiertas_por_prioridad(self) -> tuple[Emergencia, ...]:
        """PV03: Alta, Media, Baja y, a igual gravedad, la aceptada primero."""
        return abiertas_por_prioridad(self._emergencias.listar(self._flota.cargar()))

    def todas(self) -> list[Emergencia]:
        return self._emergencias.listar(self._flota.cargar())

    def obtener(self, emergencia_id: str) -> Emergencia:
        return self._obtener(emergencia_id, self._flota.cargar())

    def de_aviso(self, aviso_id: str) -> Emergencia:
        """La emergencia que originó un aviso aceptado (404 si el aviso no fue aceptado)."""
        for emergencia in self._emergencias.listar(self._flota.cargar()):
            if emergencia.aviso_id == aviso_id:
                return emergencia
        raise EmergenciaNoEncontrada(f"El aviso {aviso_id} no originó una emergencia")

    def misiones_del_jefe(self, jefe_id: str) -> list[tuple[Emergencia, VistaMision]]:
        """Misiones asignadas o en ejecución de la unidad que dirige `jefe_id` (§2.3)."""
        flota = self._flota.cargar()
        unidades_del_jefe = []
        for unidad in flota.unidades:
            if unidad.jefe.id == jefe_id:
                unidades_del_jefe.append(unidad.id)
        misiones_del_jefe = []
        for emergencia in self._emergencias.listar(flota):
            for mision in emergencia.misiones:
                if mision.unidad_id in unidades_del_jefe:
                    misiones_del_jefe.append((emergencia, mision))
        return misiones_del_jefe

    # ── Operador (§2.2) ────────────────────────────────────────

    def crear_mision(self, emergencia_id: str, operador_id: str, tipo: TipoMision, objetivo: str,
                     cantidad_personas: int | None) -> VistaMision:
        mision = crear_mision(tipo, objetivo, cantidad_personas)   # la fábrica elige la clase; el dominio valida
        flota = self._flota.cargar()
        emergencia = self._obtener(emergencia_id, flota)
        emergencia.crear_mision(mision, operador_id, self._reloj())
        self._guardar(emergencia, flota)
        return self._vista(emergencia, mision.id)

    def asignar(self, emergencia_id: str, mision_id: str, unidad_id: str, operador_id: str) -> VistaMision:
        """El operador asigna la unidad: la emergencia verifica todo y recién ahí la reserva (§8.2)."""
        flota = self._flota.cargar()
        emergencia = self._obtener(emergencia_id, flota)
        unidad = flota.unidad(unidad_id)                           # 404 si no existe
        emergencia.asignar_mision(mision_id, unidad, operador_id, self._reloj())
        self._guardar(emergencia, flota)
        return self._vista(emergencia, mision_id)

    def reasignar(self, emergencia_id: str, mision_id: str, unidad_id: str, operador_id: str) -> VistaMision:
        flota = self._flota.cargar()
        emergencia = self._obtener(emergencia_id, flota)
        unidad_nueva = flota.unidad(unidad_id)
        emergencia.reasignar_mision(mision_id, unidad_nueva, operador_id, self._reloj())
        self._guardar(emergencia, flota)
        return self._vista(emergencia, mision_id)

    def cancelar(self, emergencia_id: str, mision_id: str, operador_id: str) -> VistaMision:
        flota = self._flota.cargar()
        emergencia = self._obtener(emergencia_id, flota)
        emergencia.cancelar_mision(mision_id, operador_id, self._reloj())
        self._guardar(emergencia, flota)
        return self._vista(emergencia, mision_id)

    # ── Jefe de unidad (§2.3) ──────────────────────────────────

    def rechazar(self, emergencia_id: str, mision_id: str, jefe_id: str, justificacion: str) -> VistaMision:
        flota = self._flota.cargar()
        emergencia = self._obtener(emergencia_id, flota)
        emergencia.rechazar_mision(mision_id, jefe_id, justificacion, self._reloj())
        self._guardar(emergencia, flota)
        return self._vista(emergencia, mision_id)

    def iniciar(self, emergencia_id: str, mision_id: str, jefe_id: str) -> VistaMision:
        flota = self._flota.cargar()
        emergencia = self._obtener(emergencia_id, flota)
        emergencia.iniciar_mision(mision_id, jefe_id, self._reloj())
        self._guardar(emergencia, flota)
        return self._vista(emergencia, mision_id)

    def registrar_novedad(self, emergencia_id: str, mision_id: str, jefe_id: str, texto: str) -> VistaMision:
        flota = self._flota.cargar()
        emergencia = self._obtener(emergencia_id, flota)
        emergencia.registrar_novedad(mision_id, jefe_id, texto, self._reloj())
        self._guardar(emergencia, flota)
        return self._vista(emergencia, mision_id)

    def finalizar(self, emergencia_id: str, mision_id: str, jefe_id: str, resultado: ResultadoMision,
                  tareas: str) -> VistaMision:
        flota = self._flota.cargar()
        emergencia = self._obtener(emergencia_id, flota)
        emergencia.finalizar_mision(mision_id, jefe_id, resultado, tareas, self._reloj())
        self._guardar(emergencia, flota)
        return self._vista(emergencia, mision_id)

    # ── Supervisor (§2.5, §7.2) ────────────────────────────────

    def cerrar(self, emergencia_id: str, supervisor_id: str) -> Emergencia:
        flota = self._flota.cargar()
        emergencia = self._obtener(emergencia_id, flota)
        emergencia.cerrar(supervisor_id, self._reloj())
        self._emergencias.guardar(emergencia)
        return emergencia

    # ── Privados ───────────────────────────────────────────────

    def _obtener(self, emergencia_id: str, flota: Flota) -> Emergencia:
        """Privado: busca la emergencia o lanza EmergenciaNoEncontrada (404)."""
        emergencia = self._emergencias.obtener(emergencia_id, flota)
        if emergencia is None:
            raise EmergenciaNoEncontrada(f"No existe la emergencia {emergencia_id}")
        return emergencia

    def _guardar(self, emergencia: Emergencia, flota: Flota) -> None:
        """Privado: guarda las unidades y la emergencia.

        Se guardan todas las unidades de la flota: así queda guardada tanto la unidad
        que se reservó como la que se liberó, sin tener que averiguar cuál cambió.
        """
        for unidad in flota.unidades:
            self._flota.guardar_unidad(unidad)
        self._emergencias.guardar(emergencia)

    def _vista(self, emergencia: Emergencia, mision_id: str) -> VistaMision:
        """Privado: la foto de solo lectura de una misión de la emergencia."""
        for mision in emergencia.misiones:
            if mision.id == mision_id:
                return mision
        raise NoEncontrado(f"La emergencia no tiene la misión {mision_id}")
