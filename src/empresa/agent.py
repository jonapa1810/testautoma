"""Un agente: dueño de un dominio, con acceso al Bus para negociar y con
tareas propias de implementación que ejecuta cuando no están bloqueadas."""

from __future__ import annotations

from .bus import Bus
from .models import EstadoTarea, Tarea, TipoRespuesta


class Agente:
    def __init__(self, dominio: str, bus: Bus) -> None:
        self.dominio = dominio
        self.bus = bus

    # -- trabajo de implementación ------------------------------------------

    def ejecutar_tareas_listas(self) -> list[Tarea]:
        """Ejecuta ahora mismo todo lo que no dependa de nada pendiente.

        Esto es lo que garantiza que el trabajo independiente nunca se
        detenga: no hay ningún paso intermedio que espere a las tareas
        bloqueadas de este mismo agente.
        """
        listas = self.bus.tareas_listas_para(self.dominio)
        for tarea in listas:
            print(f"  [{self.dominio}] trabajando → {tarea.descripcion}")
            tarea.estado = EstadoTarea.HECHA
        return listas

    def tareas_en_espera(self) -> list[Tarea]:
        return self.bus.tareas_bloqueadas_de(self.dominio)

    # -- cola de gobernanza (visibilidad) ------------------------------------

    def mostrar_tareas_de_proceso_pendientes(self) -> None:
        for t in self.bus.tareas_proceso_pendientes(self.dominio):
            print(f"  [{self.dominio}] tarea asignada → {t.accion.value} ({t.do_clave})")

    # -- negociación (Flujo Organizacional, etapas 5-8) ----------------------

    def crear_propuesta(self, clave: str, problema: str, propuesta: str, justificacion: str, impacto_esperado: str):
        print(f"  [{self.dominio}] crea Propuesta de Acuerdo para '{clave}'")
        return self.bus.crear_propuesta(clave, self.dominio, problema, propuesta, justificacion, impacto_esperado)

    def responder(self, clave: str, tipo: TipoRespuesta, justificacion: str):
        print(f"  [{self.dominio}] responde a '{clave}': {tipo.value} — {justificacion}")
        return self.bus.responder(clave, self.dominio, tipo, justificacion)

    def re_proponer(self, clave: str, propuesta: str, justificacion: str, impacto_esperado: str):
        print(f"  [{self.dominio}] reformula la propuesta de '{clave}'")
        return self.bus.re_proponer(clave, self.dominio, propuesta, justificacion, impacto_esperado)

    def cerrar(self, clave: str, decision_final: str, impacto_por_dominio: dict[str, str]):
        print(f"  [{self.dominio}] integra respuestas, cierra '{clave}' y emite el RDO")
        return self.bus.cerrar(clave, self.dominio, decision_final, impacto_por_dominio)

    def escalar(self, clave: str, motivo: str):
        print(f"  [{self.dominio}] escala '{clave}' al Arquitecto Principal: {motivo}")
        return self.bus.escalar(clave, self.dominio, motivo)

    # -- Arquitecto Principal ------------------------------------------------

    def resolver_escalacion(self, clave: str, decision_final: str, impacto_por_dominio: dict[str, str], notas: str):
        print(f"  [{self.dominio}] resuelve la escalación de '{clave}'")
        return self.bus.resolver_escalacion(clave, decision_final, impacto_por_dominio, notas)
