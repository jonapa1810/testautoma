"""Carga el Catálogo de Decisiones Organizacionales desde YAML.

El catálogo es la única fuente de verdad sobre quién es dueño de qué
decisión, a quién hay que consultar, y con qué nivel de gobernanza (tipo).
El Bus nunca decide esto por su cuenta: lo consulta aquí.
"""

from __future__ import annotations

from pathlib import Path

import yaml


def cargar_catalogo(path: str | Path) -> dict:
    """Devuelve {"dominios": [...], "decisiones": {...}}."""
    data = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    data.setdefault("dominios", [])
    data.setdefault("decisiones", {})
    return data


def _decision(decisiones: dict[str, dict], clave: str) -> dict:
    if clave not in decisiones:
        raise KeyError(
            f"'{clave}' no existe en el catálogo de decisiones. "
            "Antes de proponer nada, agrega la decisión al catálogo."
        )
    return decisiones[clave]


def dominio_propietario(decisiones: dict[str, dict], clave: str) -> str:
    return _decision(decisiones, clave)["dominio_propietario"]


def tipo_decision(decisiones: dict[str, dict], clave: str) -> str:
    return _decision(decisiones, clave).get("tipo", "compartida").lower()


def dominios_participantes(
    decisiones: dict[str, dict], clave: str, todos_los_dominios: list[str]
) -> list[str]:
    entrada = _decision(decisiones, clave)
    propietario = entrada["dominio_propietario"]
    participantes = list(entrada.get("dominios_participantes", []))
    if participantes == ["Todos"]:
        return [d for d in todos_los_dominios if d != propietario]
    return participantes
