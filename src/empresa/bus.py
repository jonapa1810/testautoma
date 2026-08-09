"""El Bus organizacional (SGCO) — implementa el Flujo Organizacional v0.1:

CO recibido → identificar DOs en el catálogo → crear DOs → asignar tarea de
"crear propuesta" al propietario → propuesta → tareas de "responder" a los
participantes → tarea de "integrar respuestas" al propietario → cerrar
(o iterar propuesta, o escalar) → RDO → tareas de implementación por
dominio → validación → cierre del CO cuando todas sus DOs están
implementadas.

Los agentes nunca se coordinan entre sí directamente: todo pasa por aquí,
y el Bus es quien decide qué tarea le toca a quién después de cada paso.
"""

from __future__ import annotations

import itertools
import json
from datetime import datetime, timezone
from pathlib import Path

from .catalog import dominio_propietario, dominios_participantes, tipo_decision
from .models import (
    AccionProceso,
    CambioOrganizacional,
    Decision,
    EstadoCO,
    EstadoDecision,
    EstadoTarea,
    Respuesta,
    Tarea,
    TareaProceso,
    TipoDecision,
    TipoRespuesta,
)


class ErrorDeProtocolo(Exception):
    """Se violó una regla del Manual de Ingeniería."""


class Bus:
    def __init__(self, catalogo: dict, rdo_dir: str | Path = "rdo") -> None:
        self.decisiones_catalogo: dict[str, dict] = catalogo["decisiones"]
        self.dominios: list[str] = catalogo["dominios"]
        self.rdo_dir = Path(rdo_dir)
        self.rdo_dir.mkdir(parents=True, exist_ok=True)

        self.cambios: dict[str, CambioOrganizacional] = {}
        self.decisiones: dict[str, Decision] = {}
        self.tareas_proceso: list[TareaProceso] = []
        self.tareas: list[Tarea] = []

        self._contador_tarea_proceso = itertools.count(1)

    # -- Etapas 1-4: recepción del cambio y creación de las DO ------------

    def recibir_cambio(
        self, co_clave: str, descripcion: str, claves_do: list[str]
    ) -> CambioOrganizacional:
        if not claves_do:
            raise ErrorDeProtocolo("Un Cambio Organizacional debe afectar al menos una DO.")

        co = CambioOrganizacional(clave=co_clave, descripcion=descripcion, decisiones=list(claves_do))
        self.cambios[co_clave] = co

        for clave in claves_do:
            propietario = dominio_propietario(self.decisiones_catalogo, clave)
            decision = Decision(
                clave=clave,
                co_clave=co_clave,
                dominio_propietario=propietario,
                dominios_participantes=dominios_participantes(
                    self.decisiones_catalogo, clave, self.dominios
                ),
                tipo=TipoDecision(tipo_decision(self.decisiones_catalogo, clave)),
            )
            self.decisiones[clave] = decision
            self._asignar_tarea_proceso(clave, propietario, AccionProceso.CREAR_PROPUESTA)

        co.estado = EstadoCO.EN_PROCESO
        return co

    # -- Etapa 5: inicio de la conversación --------------------------------

    def crear_propuesta(
        self,
        clave: str,
        dominio: str,
        problema: str,
        propuesta: str,
        justificacion: str,
        impacto_esperado: str,
    ) -> Decision:
        decision = self._decision(clave)
        if decision.estado != EstadoDecision.INICIADA:
            raise ErrorDeProtocolo(f"'{clave}' ya tiene una propuesta en curso ({decision.estado.value}).")
        if dominio != decision.dominio_propietario:
            raise ErrorDeProtocolo(
                f"Regla 2: '{dominio}' no es el dominio propietario de '{clave}' "
                f"(lo es '{decision.dominio_propietario}')."
            )
        self._consumir_tarea_proceso(clave, dominio, AccionProceso.CREAR_PROPUESTA)

        decision.problema = problema
        decision.propuesta = propuesta
        decision.justificacion = justificacion
        decision.impacto_esperado = impacto_esperado
        decision.estado = EstadoDecision.EN_DISCUSION

        # Etapa 6: participación de los dominios
        for participante in decision.dominios_participantes:
            self._asignar_tarea_proceso(clave, participante, AccionProceso.RESPONDER)
        return decision

    # -- Etapa 6: respuesta de un participante -----------------------------

    def responder(self, clave: str, dominio: str, tipo: TipoRespuesta, justificacion: str) -> Decision:
        decision = self._decision_en_discusion(clave)
        if dominio not in decision.dominios_participantes:
            raise ErrorDeProtocolo(f"'{dominio}' no participa en '{clave}'.")
        if not justificacion.strip():
            raise ErrorDeProtocolo("Regla 5: toda respuesta debe justificar el impacto sobre tu dominio.")

        self._consumir_tarea_proceso(clave, dominio, AccionProceso.RESPONDER)
        decision.respuestas[dominio] = Respuesta(dominio=dominio, tipo=tipo, justificacion=justificacion)

        # Etapa 7: cuando todos respondieron, se asigna integrar respuestas
        if not decision.dominios_pendientes_de_responder():
            self._asignar_tarea_proceso(
                clave, decision.dominio_propietario, AccionProceso.INTEGRAR_RESPUESTAS
            )
        return decision

    # -- Etapa 8, camino "emitir nueva propuesta" --------------------------

    def re_proponer(
        self, clave: str, dominio: str, propuesta: str, justificacion: str, impacto_esperado: str
    ) -> Decision:
        decision = self._decision_en_discusion(clave)
        if dominio != decision.dominio_propietario:
            raise ErrorDeProtocolo("Regla 5: solo el dominio propietario puede reformular la propuesta.")
        self._consumir_tarea_proceso(clave, dominio, AccionProceso.INTEGRAR_RESPUESTAS)

        decision.propuesta = propuesta
        decision.justificacion = justificacion
        decision.impacto_esperado = impacto_esperado
        decision.respuestas = {}
        for participante in decision.dominios_participantes:
            self._asignar_tarea_proceso(clave, participante, AccionProceso.RESPONDER)
        return decision

    # -- Etapa 8 (cerrar) + 9 (RDO) + 10 (tareas de implementación) --------

    def cerrar(
        self, clave: str, dominio: str, decision_final: str, impacto_por_dominio: dict[str, str]
    ) -> Decision:
        decision = self._decision_en_discusion(clave)
        if dominio != decision.dominio_propietario:
            raise ErrorDeProtocolo(
                f"Regla 5: solo el dominio propietario cierra ('{decision.dominio_propietario}')."
            )

        pendientes = decision.dominios_pendientes_de_responder()
        if pendientes:
            raise ErrorDeProtocolo(f"Faltan respuestas de: {pendientes}.")

        if decision.tipo != TipoDecision.EXCLUSIVA and decision.hay_desacuerdo_sin_resolver():
            raise ErrorDeProtocolo(
                f"Regla 6: '{clave}' es '{decision.tipo.value}' — requiere acuerdo real. "
                "Resuelve el desacuerdo (re_proponer) o escala() al Arquitecto Principal."
            )

        self._consumir_tarea_proceso(clave, dominio, AccionProceso.INTEGRAR_RESPUESTAS)
        self._finalizar_cierre(decision, decision_final, impacto_por_dominio)
        return decision

    def escalar(self, clave: str, dominio: str, motivo: str) -> Decision:
        decision = self._decision_en_discusion(clave)
        self._consumir_tarea_proceso(clave, dominio, AccionProceso.INTEGRAR_RESPUESTAS, opcional=True)
        decision.estado = EstadoDecision.ESCALADA
        decision.motivo_escalacion = motivo
        return decision

    # -- El Arquitecto Principal resuelve una decisión escalada -------------

    def resolver_escalacion(
        self, clave: str, decision_final: str, impacto_por_dominio: dict[str, str], notas: str
    ) -> Decision:
        decision = self._decision(clave)
        if decision.estado != EstadoDecision.ESCALADA:
            raise ErrorDeProtocolo(
                f"'{clave}' no está escalada (está '{decision.estado.value}') — el Arquitecto "
                "solo resuelve decisiones que fueron escaladas por su propietario."
            )
        if not notas.strip():
            raise ErrorDeProtocolo("El Arquitecto debe dejar constancia de por qué resolvió así.")

        decision.resuelto_por_arquitecto = True
        decision.notas_arquitecto = notas
        self._finalizar_cierre(decision, decision_final, impacto_por_dominio)
        return decision

    def _finalizar_cierre(
        self, decision: Decision, decision_final: str, impacto_por_dominio: dict[str, str]
    ) -> None:
        """Etapa 9 (RDO) + 10 (tareas de implementación), común a un cierre
        normal y a una resolución del Arquitecto sobre una escalación."""
        decision.estado = EstadoDecision.CERRADA
        decision.decision_final = decision_final
        decision.impacto_por_dominio = impacto_por_dominio
        decision.cerrada_en = datetime.now(timezone.utc)

        self._emitir_rdo(decision)

        for dominio_impl, detalle in impacto_por_dominio.items():
            self.tareas.append(
                Tarea(
                    id=f"{decision.clave}::impl::{dominio_impl}",
                    dominio=dominio_impl,
                    descripcion=detalle,
                    depende_de=decision.clave,
                    estado=EstadoTarea.PENDIENTE,
                )
            )
        for tarea in self.tareas:
            if tarea.depende_de == decision.clave and tarea.estado == EstadoTarea.BLOQUEADA:
                tarea.estado = EstadoTarea.PENDIENTE

    # -- Etapa 11 (validación) y 12 (cierre del CO) -------------------------

    def revisar_validaciones(self) -> list[str]:
        """Promueve DOs cerradas a 'implementada' cuando ya no les queda
        trabajo pendiente, y cierra el CO cuando todas sus DOs lo están.
        Devuelve las claves (DO o CO) que cambiaron de estado en esta pasada.
        """
        cambios: list[str] = []

        for clave, decision in self.decisiones.items():
            if decision.estado != EstadoDecision.CERRADA:
                continue
            ligadas = [t for t in self.tareas if t.depende_de == clave]
            if all(t.estado == EstadoTarea.HECHA for t in ligadas):
                decision.estado = EstadoDecision.IMPLEMENTADA
                cambios.append(clave)

        for co_clave, co in self.cambios.items():
            if co.estado != EstadoCO.EN_PROCESO:
                continue
            decisiones_co = [self.decisiones[c] for c in co.decisiones]
            if all(d.estado == EstadoDecision.IMPLEMENTADA for d in decisiones_co):
                co.estado = EstadoCO.CERRADO
                cambios.append(co_clave)

        return cambios

    # -- tareas de implementación (trabajo de producto) --------------------

    def registrar_tareas(self, tareas: list[Tarea]) -> None:
        self.tareas.extend(tareas)

    def tareas_listas_para(self, dominio: str) -> list[Tarea]:
        return [t for t in self.tareas if t.dominio == dominio and t.estado == EstadoTarea.PENDIENTE]

    def tareas_bloqueadas_de(self, dominio: str) -> list[Tarea]:
        return [t for t in self.tareas if t.dominio == dominio and t.estado == EstadoTarea.BLOQUEADA]

    # -- cola de tareas de proceso (gobernanza) -----------------------------

    def tareas_proceso_pendientes(self, dominio: str) -> list[TareaProceso]:
        return [
            t
            for t in self.tareas_proceso
            if t.dominio == dominio and t.estado == EstadoTarea.PENDIENTE
        ]

    def _asignar_tarea_proceso(self, do_clave: str, dominio: str, accion: AccionProceso) -> TareaProceso:
        tarea = TareaProceso(
            id=f"task-{next(self._contador_tarea_proceso):04d}",
            do_clave=do_clave,
            dominio=dominio,
            accion=accion,
        )
        self.tareas_proceso.append(tarea)
        return tarea

    def _consumir_tarea_proceso(
        self, do_clave: str, dominio: str, accion: AccionProceso, opcional: bool = False
    ) -> None:
        for tarea in self.tareas_proceso:
            if (
                tarea.do_clave == do_clave
                and tarea.dominio == dominio
                and tarea.accion == accion
                and tarea.estado == EstadoTarea.PENDIENTE
            ):
                tarea.estado = EstadoTarea.HECHA
                return
        if not opcional:
            raise ErrorDeProtocolo(
                f"No hay una tarea de proceso pendiente para que '{dominio}' haga "
                f"'{accion.value}' sobre '{do_clave}' — el Bus no la asignó (todavía)."
            )

    # -- internos ------------------------------------------------------------

    def _decision(self, clave: str) -> Decision:
        decision = self.decisiones.get(clave)
        if decision is None:
            raise ErrorDeProtocolo(f"No existe ninguna DO con clave '{clave}'.")
        return decision

    def _decision_en_discusion(self, clave: str) -> Decision:
        decision = self._decision(clave)
        if decision.estado != EstadoDecision.EN_DISCUSION:
            raise ErrorDeProtocolo(f"'{clave}' no está en discusión (está '{decision.estado.value}').")
        return decision

    def _emitir_rdo(self, decision: Decision) -> Path:
        payload = {
            "co_clave": decision.co_clave,
            "decision_organizacional": decision.clave,
            "dominio_propietario": decision.dominio_propietario,
            "dominios_participantes": decision.dominios_participantes,
            "tipo": decision.tipo.value,
            "cambio_recibido": decision.problema,
            "acuerdos_alcanzados": decision.propuesta,
            "respuestas": {
                d: {"tipo": r.tipo.value, "justificacion": r.justificacion}
                for d, r in decision.respuestas.items()
            },
            "decision_final": decision.decision_final,
            "impacto_por_dominio": decision.impacto_por_dominio,
            "resuelto_por_arquitecto": decision.resuelto_por_arquitecto,
            "notas_arquitecto": decision.notas_arquitecto,
            "estado": decision.estado.value,
            "cerrada_en": decision.cerrada_en.isoformat() if decision.cerrada_en else None,
        }
        json_path = self.rdo_dir / f"{decision.clave}.json"
        json_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

        md_path = self.rdo_dir / f"{decision.clave}.md"
        md_path.write_text(self._render_rdo_markdown(decision), encoding="utf-8")
        return md_path

    @staticmethod
    def _render_rdo_markdown(decision: Decision) -> str:
        respuestas = "\n".join(
            f"- **{d}** → {r.tipo.value}: {r.justificacion}" for d, r in decision.respuestas.items()
        ) or "- (sin participantes)"
        impacto = "\n".join(
            f"- **{dom}**: {imp}" for dom, imp in decision.impacto_por_dominio.items()
        )
        arquitecto = (
            f"\n## Resuelto por el Arquitecto Principal\n{decision.notas_arquitecto}\n"
            if decision.resuelto_por_arquitecto
            else ""
        )
        return f"""# Registro de Decisión Organizacional

**Cambio Organizacional:** {decision.co_clave}
**Decisión organizacional:** {decision.clave}  ({decision.tipo.value})
**Dominio propietario:** {decision.dominio_propietario}
**Dominios participantes:** {", ".join(decision.dominios_participantes) or "—"}

## Cambio recibido
{decision.problema}

## Acuerdo alcanzado
{decision.propuesta}

### Justificación del propietario
{decision.justificacion}

### Respuestas de los participantes
{respuestas}
{arquitecto}
## Decisión final
{decision.decision_final}

## Impacto por dominio
{impacto}

**Estado:** {decision.estado.value}
**Cerrada:** {decision.cerrada_en.isoformat() if decision.cerrada_en else "—"}
"""
