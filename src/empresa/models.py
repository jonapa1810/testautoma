"""Vocabulario del Bus, siguiendo el Flujo Organizacional v0.1:

Cambio Organizacional (CO) → una o más Decisiones Organizacionales (DO) →
Tareas de Proceso (la negociación en sí, generadas por el Bus) → Registro
de Decisión (RDO) → Tareas de Implementación → Validación → cierre del CO.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum


class EstadoCO(str, Enum):
    RECIBIDO = "recibido"
    EN_PROCESO = "en_proceso"
    CERRADO = "cerrado"


class EstadoDecision(str, Enum):
    INICIADA = "iniciada"        # creada, tarea asignada al propietario, sin propuesta aún
    EN_DISCUSION = "en_discusion"  # propuesta enviada, esperando/integrando respuestas
    CERRADA = "cerrada"          # RDO emitido, pendiente de implementar
    IMPLEMENTADA = "implementada"  # todas las tareas de implementación quedaron hechas
    ESCALADA = "escalada"


class EstadoTarea(str, Enum):
    PENDIENTE = "pendiente"
    BLOQUEADA = "bloqueada"
    HECHA = "hecha"


class TipoRespuesta(str, Enum):
    ACEPTO = "acepto"
    NO_ACEPTO = "no_acepto"
    ALTERNATIVA = "alternativa"


class TipoDecision(str, Enum):
    EXCLUSIVA = "exclusiva"
    COMPARTIDA = "compartida"
    ORGANIZACIONAL = "organizacional"


class AccionProceso(str, Enum):
    CREAR_PROPUESTA = "crear_propuesta_de_acuerdo"
    RESPONDER = "responder"
    INTEGRAR_RESPUESTAS = "integrar_respuestas"


@dataclass
class Respuesta:
    dominio: str
    tipo: TipoRespuesta
    justificacion: str


@dataclass
class CambioOrganizacional:
    """Etapa 1: el disparador. Un CO puede afectar una o más DO."""

    clave: str
    descripcion: str
    decisiones: list[str]
    estado: EstadoCO = EstadoCO.RECIBIDO


@dataclass
class Decision:
    """Una Decisión Organizacional (DO), ligada siempre a un CO."""

    clave: str
    co_clave: str
    dominio_propietario: str
    dominios_participantes: list[str]
    tipo: TipoDecision = TipoDecision.COMPARTIDA
    problema: str = ""
    propuesta: str = ""
    justificacion: str = ""
    impacto_esperado: str = ""
    estado: EstadoDecision = EstadoDecision.INICIADA
    respuestas: dict[str, Respuesta] = field(default_factory=dict)
    decision_final: str | None = None
    impacto_por_dominio: dict[str, str] = field(default_factory=dict)
    motivo_escalacion: str | None = None
    resuelto_por_arquitecto: bool = False
    notas_arquitecto: str | None = None
    iniciada_en: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    cerrada_en: datetime | None = None

    def dominios_pendientes_de_responder(self) -> list[str]:
        return [d for d in self.dominios_participantes if d not in self.respuestas]

    def hay_desacuerdo_sin_resolver(self) -> bool:
        return any(r.tipo != TipoRespuesta.ACEPTO for r in self.respuestas.values())


@dataclass
class TareaProceso:
    """Etapas 4/6/7: trabajo de gobernanza que el Bus asigna automáticamente
    (crear una propuesta, responder, integrar respuestas) — no es trabajo
    de producto, es trabajo de decidir."""

    id: str
    do_clave: str
    dominio: str
    accion: AccionProceso
    estado: EstadoTarea = EstadoTarea.PENDIENTE


@dataclass
class Tarea:
    """Etapa 10: trabajo de implementación de producto. `depende_de` liga
    la tarea a la DO que la originó (o la bloquea, si se declaró antes de
    que la DO se cerrara)."""

    id: str
    dominio: str
    descripcion: str
    depende_de: str | None = None
    estado: EstadoTarea = EstadoTarea.PENDIENTE
