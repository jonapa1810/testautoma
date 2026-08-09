#!/usr/bin/env python3
"""Caso de ejemplo de punta a punta, siguiendo el Flujo Organizacional v0.1:

CO-001: "Una habitación ahora puede pertenecer a múltiples hoteles."

Afecta dos decisiones del catálogo:
  - relacion_hotel_habitacion (dueño PMS, participan CMS y API)
  - modelo_disponibilidad     (dueño PMS, participa API)

CMS tiene además trabajo propio que no depende de nada de este cambio, y
WEB tiene una tarea que sí depende de 'relacion_hotel_habitacion'. El CO
no se cierra hasta que AMBAS decisiones quedan implementadas.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from empresa.agent import Agente  # noqa: E402
from empresa.bus import Bus  # noqa: E402
from empresa.catalog import cargar_catalogo  # noqa: E402
from empresa.engine import correr_ronda  # noqa: E402
from empresa.models import EstadoTarea, Tarea, TipoRespuesta  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
CO = "CO-001"
DO1 = "relacion_hotel_habitacion"
DO2 = "modelo_disponibilidad"


def main() -> None:
    catalogo = cargar_catalogo(RAIZ / "data" / "catalogo_decisiones.yaml")
    bus = Bus(catalogo, rdo_dir=RAIZ / "rdo")

    pms = Agente("PMS", bus)
    cms = Agente("CMS", bus)
    api = Agente("API", bus)
    web = Agente("WEB", bus)

    # Trabajo que ya existía, independiente del cambio que viene.
    bus.registrar_tareas(
        [
            Tarea("cms-1", "CMS", "publicar contenido de temporada"),
            Tarea("web-1", "WEB", "maquetar el flujo de checkout"),
            Tarea(
                "web-2",
                "WEB",
                "mostrar en el buscador que una habitación aparece en varios hoteles",
                depende_de=DO1,
                estado=EstadoTarea.BLOQUEADA,
            ),
        ]
    )

    correr_ronda([pms, cms, api, web], bus, "Ronda 1 — antes del cambio de negocio")

    print(f"\n=== Etapa 1-4: llega {CO} y el Bus identifica/crea las DO ===")
    bus.recibir_cambio(
        CO,
        descripcion="Una habitación ahora puede pertenecer a múltiples hoteles.",
        claves_do=[DO1, DO2],
    )

    correr_ronda([pms, cms, api, web], bus, "Ronda 2 — el Bus ya asignó 'crear propuesta' a PMS")

    print(f"\n=== Etapa 5: PMS abre las dos conversaciones ===")
    pms.crear_propuesta(
        clave=DO1,
        problema="Ventas quiere vender la misma habitación física bajo dos marcas/hoteles.",
        propuesta="Una Habitación pasa a tener una lista de Hoteles asociados en vez de uno solo.",
        justificacion="Es un cambio de modelo de datos que vive en PMS.",
        impacto_esperado="El identificador de habitación deja de mapear 1:1 a un hotel.",
    )
    pms.crear_propuesta(
        clave=DO2,
        problema="La disponibilidad se calculaba por hotel; ahora una habitación puede tener disponibilidad compartida entre hoteles.",
        propuesta="El cálculo de disponibilidad se hace por habitación, no por hotel.",
        justificacion="Consecuencia directa del nuevo modelo Hotel↔Habitación.",
        impacto_esperado="Dos hoteles pueden competir por la disponibilidad de la misma habitación.",
    )

    correr_ronda([pms, cms, api, web], bus, "Ronda 3 — participantes tienen 'responder' pendiente")

    print(f"\n=== Etapa 6: los participantes responden ===")
    cms.responder(DO1, TipoRespuesta.ACEPTO, "El modelo de contenido referencia habitaciones por id; una lista de hoteles no rompe esa referencia.")
    api.responder(DO1, TipoRespuesta.ACEPTO, "El contrato ya versiona por reservación; podemos extenderlo sin romper a consumidores existentes.")
    api.responder(DO2, TipoRespuesta.ACEPTO, "El endpoint de disponibilidad puede aceptar múltiples hotel_id sin cambiar su forma de respuesta.")

    correr_ronda([pms, cms, api, web], bus, "Ronda 4 — PMS tiene 'integrar respuestas' pendiente")

    print(f"\n=== Etapa 8-9: PMS integra, cierra y emite el RDO de cada DO ===")
    pms.cerrar(
        clave=DO1,
        decision_final="Habitación tendrá 'hoteles: []'; el contrato de API expone 'estadias' en vez de 'hotel_id' singular.",
        impacto_por_dominio={
            "PMS": "migrar el modelo de Habitación a lista de Hoteles.",
            "CMS": "actualizar referencias de contenido a habitación (sin cambio de esquema).",
            "API": "versionar el contrato para exponer 'estadias' manteniendo compatibilidad.",
            "WEB": "actualizar la pantalla de búsqueda para mostrar los hoteles de una habitación.",
        },
    )
    pms.cerrar(
        clave=DO2,
        decision_final="La disponibilidad se calcula por habitación y se proyecta a cada hotel asociado.",
        impacto_por_dominio={
            "PMS": "recalcular disponibilidad a nivel de habitación.",
            "API": "exponer disponibilidad por habitación en el endpoint existente.",
        },
    )

    correr_ronda([pms, cms, api, web], bus, "Ronda 5 — Etapa 10: implementación por dominio")
    correr_ronda([pms, cms, api, web], bus, "Ronda 6 — Etapa 11-12: validación y cierre del CO")

    print(f"\nEstado final:")
    print(f"  {CO}: {bus.cambios[CO].estado.value}")
    print(f"  {DO1}: {bus.decisiones[DO1].estado.value}")
    print(f"  {DO2}: {bus.decisiones[DO2].estado.value}")
    print(f"\nRDOs escritos en: {RAIZ / 'rdo'}")


if __name__ == "__main__":
    main()
