#!/usr/bin/env python3
"""Segundo ejemplo: cubre los caminos que reservacion_multihotel.py no toca.

CO-002: "Unificar identidad de habitaciones y política de tarifas entre
hoteles hermanos."

- identidad_unica_habitacion (exclusiva): PMS propone, API objeta, PMS
  cierra igual — en una decisión exclusiva la objeción no bloquea.
- modelo_tarifas (compartida): PMS propone, API objeta con motivo real,
  PMS reformula la propuesta, API sigue sin aceptar, PMS escala, y el
  Arquitecto Principal resuelve.

Nota: aquí no hay tareas de implementación pre-registradas (a diferencia
del primer ejemplo) porque el punto de este script es el ciclo de
negociación en sí, no el bloqueo/desbloqueo de trabajo en paralelo.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from empresa.agent import Agente  # noqa: E402
from empresa.bus import Bus  # noqa: E402
from empresa.catalog import cargar_catalogo  # noqa: E402
from empresa.engine import correr_ronda  # noqa: E402
from empresa.models import TipoRespuesta  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
CO = "CO-002"
DO1 = "identidad_unica_habitacion"
DO2 = "modelo_tarifas"


def main() -> None:
    catalogo = cargar_catalogo(RAIZ / "data" / "catalogo_decisiones.yaml")
    bus = Bus(catalogo, rdo_dir=RAIZ / "rdo")

    pms = Agente("PMS", bus)
    api = Agente("API", bus)
    arquitecto = Agente("ARQUITECTO", bus)

    print(f"\n=== Etapa 1-4: llega {CO} ===")
    bus.recibir_cambio(
        CO,
        descripcion="Unificar identidad de habitaciones y política de tarifas entre hoteles hermanos.",
        claves_do=[DO1, DO2],
    )

    correr_ronda([pms, api], bus, "Ronda 1 — PMS tiene 'crear propuesta' pendiente en ambas DO")

    print("\n=== Caso 1 (exclusiva): PMS propone, API objeta, PMS cierra igual ===")
    pms.crear_propuesta(
        clave=DO1,
        problema="Dos hoteles hermanos listan la misma habitación física con IDs distintos.",
        propuesta="El identificador único de habitación lo asigna PMS de forma centralizada, sin importar cuántos hoteles la listen.",
        justificacion="Es un problema de identidad de datos que vive enteramente en el dominio de PMS.",
        impacto_esperado="Los IDs de habitación duplicados se fusionan.",
    )

    correr_ronda([pms, api], bus, "Ronda 2 — API tiene 'responder' pendiente en DO1")

    api.responder(
        DO1,
        TipoRespuesta.NO_ACEPTO,
        "Fusionar IDs de habitación rompe las reservaciones ya confirmadas que referencian el ID viejo.",
    )

    correr_ronda([pms, api], bus, "Ronda 3 — PMS tiene 'integrar respuestas' pendiente en DO1")

    pms.cerrar(
        clave=DO1,
        decision_final="El ID centralizado se asigna a partir de hoy; los IDs viejos quedan como alias de solo lectura para reservaciones existentes.",
        impacto_por_dominio={
            "PMS": "asignar el ID centralizado y mantener la tabla de alias.",
            "API": "resolver alias a ID centralizado de forma transparente para reservaciones existentes.",
        },
    )
    # DO1 es 'exclusiva': se cierra aunque API respondió NO_ACEPTO — no tiene veto.

    print("\n=== Caso 2 (compartida): objeción real, reformular, y aun así escalar ===")
    pms.crear_propuesta(
        clave=DO2,
        problema="Cada hotel hermano fija su propia tarifa para la misma habitación física.",
        propuesta="La tarifa base la fija PMS de forma centralizada; los hoteles solo aplican un descuento local.",
        justificacion="Sin una tarifa base única, el modelo de disponibilidad compartida no tiene con qué comparar precios.",
        impacto_esperado="Los hoteles pierden control total sobre su propio precio de lista.",
    )

    correr_ronda([pms, api], bus, "Ronda 4 — API tiene 'responder' pendiente en DO2")

    api.responder(
        DO2,
        TipoRespuesta.NO_ACEPTO,
        "El contrato de API expone 'precio_lista' como propiedad exclusiva de cada hotel; centralizarlo rompe a los consumidores externos que fijan promociones sobre ese precio.",
    )

    correr_ronda([pms, api], bus, "Ronda 5 — PMS tiene 'integrar respuestas' pendiente en DO2")

    pms.re_proponer(
        clave=DO2,
        propuesta="Cada hotel sigue fijando su tarifa; PMS agrega un 'precio_referencia' de solo lectura para comparar disponibilidad entre hermanos, sin tocar 'precio_lista'.",
        justificacion="Preserva el contrato existente; solo agrega un campo nuevo, no reemplaza el actual.",
        impacto_esperado="API expone un campo adicional; ningún consumidor existente se rompe.",
    )

    correr_ronda([pms, api], bus, "Ronda 6 — API tiene 'responder' pendiente de nuevo en DO2")

    api.responder(
        DO2,
        TipoRespuesta.NO_ACEPTO,
        "Un campo adicional en el mismo recurso igual obliga a versionar el contrato público; el costo de mantenimiento es el mismo que centralizar la tarifa.",
    )

    correr_ronda([pms, api], bus, "Ronda 7 — PMS tiene 'integrar respuestas' pendiente otra vez en DO2")

    pms.escalar(
        clave=DO2,
        motivo="API considera que cualquier cambio al contrato de tarifas tiene el mismo costo que centralizarla. PMS necesita comparar precios entre hoteles hermanos para el modelo de disponibilidad compartida y no ve alternativa dentro de su propio dominio.",
    )

    print("\n=== El Arquitecto Principal resuelve la escalación ===")
    arquitecto.resolver_escalacion(
        clave=DO2,
        decision_final="Se agrega 'precio_referencia' de solo lectura, como propuso PMS. API versiona su contrato (v2) pero mantiene v1 sin cambios durante dos ciclos de deprecación.",
        impacto_por_dominio={
            "PMS": "calcular y publicar 'precio_referencia' junto al precio de cada hotel.",
            "API": "publicar el contrato v2 con 'precio_referencia'; mantener v1 vigente durante la transición.",
        },
        notas="La necesidad de PMS —comparar disponibilidad entre hermanos— es real y no tiene alternativa dentro de su dominio. El costo de versionado que señala API es válido pero manejable con una ventana de deprecación; no justifica bloquear la decisión indefinidamente.",
    )

    correr_ronda([pms, api], bus, "Ronda 8 — Etapa 10-12: implementación, validación y cierre del CO")

    print("\nEstado final:")
    print(f"  {CO}: {bus.cambios[CO].estado.value}")
    print(f"  {DO1}: {bus.decisiones[DO1].estado.value}  (exclusiva, cerrada con objeción sin veto)")
    do2 = bus.decisiones[DO2]
    print(f"  {DO2}: {do2.estado.value}  (resuelta por el Arquitecto: {do2.resuelto_por_arquitecto})")
    print(f"\nRDOs escritos en: {RAIZ / 'rdo'}")


if __name__ == "__main__":
    main()
