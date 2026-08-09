# Empresa

Modelo organizacional para coordinar agentes de IA autónomos y especializados
(por dominio) de forma que puedan trabajar en paralelo sin pisarse, sin
duplicar trabajo y sin perder el porqué de lo que se decidió.

La idea central: un agente puede trabajar solo en su dominio sin pedir
permiso, pero si una decisión impacta a otro dominio, esa decisión pasa por
una conversación gobernada, se registra formalmente, y solo entonces se
implementa. El trabajo que **no** depende de esa decisión nunca se detiene.

## Estructura del repo

- `docs/manual_ingenieria.md` — las reglas de organización: qué puede hacer
  un agente solo, cuándo debe negociar, cómo se propone y cierra una
  decisión.
- `data/catalogo_decisiones.yaml` — el catálogo vivo de decisiones
  organizacionales: para cada decisión, quién es dueño y quién participa.
- `src/empresa/` — el Bus organizacional en código: el mecanismo que abre
  una decisión, recoge respuestas, la cierra, emite el Registro de Decisión
  Organizacional (RDO) y desbloquea las tareas que dependían de ella.
- `examples/reservacion_multihotel.py` — el caso de ejemplo (PMS, CMS, API,
  WEB) corriendo de punta a punta.
- `rdo/` — los registros de decisión que el Bus va emitiendo (se generan al
  correr los ejemplos).

## Cómo correr el ejemplo

```bash
python3 examples/reservacion_multihotel.py
```

Vas a ver: PMS abre la decisión, API participa, CMS sigue trabajando en lo
suyo sin enterarse, WEB se queda bloqueada, y en el momento en que se cierra
la decisión y se escribe el RDO, WEB se desbloquea y continúa.
