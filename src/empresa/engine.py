"""Motor mínimo: corre una ronda sobre todos los agentes (ejecuta lo que
cada uno tenga listo, reporta lo que sigue bloqueado) y luego revisa si
alguna DO quedó completamente implementada y si algún CO quedó cerrado.

No hay nada "inteligente" aquí a propósito: el punto del prototipo es
demostrar el mecanismo de bloqueo/desbloqueo y de cierre en cascada, no un
scheduler sofisticado.
"""

from __future__ import annotations

from .agent import Agente
from .bus import Bus


def correr_ronda(agentes: list[Agente], bus: Bus, titulo: str) -> None:
    print(f"\n--- {titulo} ---")
    for agente in agentes:
        agente.mostrar_tareas_de_proceso_pendientes()
        ejecutadas = agente.ejecutar_tareas_listas()
        bloqueadas = agente.tareas_en_espera()
        for tarea in bloqueadas:
            print(f"  [{agente.dominio}] bloqueada → {tarea.descripcion} (depende de '{tarea.depende_de}')")
        if not ejecutadas and not bloqueadas:
            continue

    cambios = bus.revisar_validaciones()
    for clave in cambios:
        if clave in bus.decisiones:
            print(f"  [Bus] '{clave}' → implementada")
        elif clave in bus.cambios:
            print(f"  [Bus] CO '{clave}' → cerrado (todas sus DO están implementadas)")
