# Empresa — informe de estado

_Última actualización: 2026-08-09. Rama: `claude/ai-agents-coordination-system-masalg`._

## 1. Qué es esto

**Empresa** es un modelo organizacional para coordinar agentes de IA
autónomos y especializados por dominio, de forma que puedan trabajar en
paralelo sin pisarse, sin duplicar trabajo, y sin perder el porqué de lo
que se decidió.

La idea en una frase: *un agente trabaja solo en su dominio sin pedir
permiso, pero si una decisión impacta a otro dominio, esa decisión pasa
por una conversación gobernada, se registra formalmente, y solo entonces
se implementa — y el trabajo que no depende de esa decisión nunca se
detiene.*

Caso de uso motivador (plataforma hotelera): PMS, CMS, API y WEB son
agentes distintos. Si alguien pide "una reservación puede incluir
habitaciones de varios hoteles", nadie debe ponerse a programar de
inmediato ni cada agente resolverlo a su manera — la organización primero
identifica qué decisión hay que tomar, quién la posee, quién debe
participar, llega a un acuerdo, lo registra, y solo entonces se
implementa.

## 2. Cómo se relaciona con lo que ya existe

Investigamos el panorama de frameworks de orquestación multiagente
(LangGraph, CrewAI, AutoGen/Microsoft Agent Framework, Temporal). La
conclusión: **la infraestructura de ejecución (grafos, paso de mensajes,
paralelismo) ya está resuelta por esos frameworks.** Lo que no existe
empaquetado es la capa de **gobernanza organizacional** — quién tiene
autoridad para decidir qué, qué se registra y por qué, cuándo alguien
debe esperar a otro. Ahí es donde Empresa aporta valor real; no compite
con esos frameworks, se construye encima de ellos (o, en este prototipo,
los sustituye por una implementación mínima propia para poder probar el
modelo sin esa dependencia).

## 3. Arquitectura del modelo

```
Cambio Organizacional (CO)
   → el Bus identifica en el Catálogo qué Decisiones Organizacionales (DO) afecta
   → por cada DO: identifica dominio propietario y dominios participantes,
     y asigna al propietario la tarea de crear una Propuesta de Acuerdo
   → el propietario abre la Propuesta de Acuerdo (conversación única)
   → los participantes responden, justificando impacto en su dominio
   → el propietario integra respuestas: cierra, reformula la propuesta,
     o escala al Arquitecto Principal
   → se emite el Registro de Decisión Organizacional (RDO)
   → se generan las tareas de implementación por dominio
   → cuando todas las tareas de una DO están hechas, la DO queda
     implementada; cuando todas las DO de un CO están implementadas,
     el CO se cierra
```

Piezas del sistema:

- **Manual de Ingeniería** (`docs/manual_ingenieria.md`) — las reglas de
  organización: rol de cada agente, cuándo trabaja solo vs. cuándo
  negocia, el ciclo completo de una decisión, los tres tipos de decisión,
  el rol del Arquitecto Principal, y los formatos de mensaje (Propuesta de
  Acuerdo, RDO).
- **Catálogo de Decisiones** (`data/catalogo_decisiones.yaml`) — 20
  decisiones reales del dominio hotelero (PMS/CMS/API/WEB), cada una con
  su dueño, participantes, y tipo de gobernanza.
- **El Bus organizacional** (`src/empresa/`) — la implementación en
  Python del ciclo completo.
- **Dos ejemplos ejecutables** (`examples/`) que corren de punta a punta.
- **RDOs generados** (`rdo/`) — la memoria organizacional real, producto
  de correr los ejemplos.

## 4. Decisiones de diseño clave (y el porqué)

- **Bloqueo selectivo, no bloqueo total.** Una tarea que depende de una
  decisión ajena se bloquea; el resto del trabajo del mismo agente sigue.
  Es el requisito original: que "el trabajo no se detenga por depender de
  alguien", pero que tampoco se decida nada de impacto cruzado sin pasar
  por gobernanza.

- **Tres tipos de decisión, no un solo nivel de gobernanza:**
  - *Exclusiva*: el propietario decide; a los consultados se les escucha
    pero no tienen veto.
  - *Compartida*: se requiere acuerdo real con los dominios listados.
  - *Organizacional*: como compartida, pero el alcance es "Todos" los
    dominios (se expande automáticamente desde el catálogo).

  Esto vino de tu catálogo real (la columna "Tipo"), no estaba en el
  diseño original — sin esto, el Bus habría tratado toda decisión como si
  necesitara consenso unánime, lo cual no reflejaba tu modelo real.

- **Un Cambio Organizacional puede tener varias Decisiones, y cada una
  avanza independiente.** El CO no se cierra hasta que *todas* sus DO
  están implementadas, pero una DO lenta o escalada no detiene a las
  demás DO del mismo CO. Esto vino directo de tu documento "Flujo
  Organizacional v0.1".

- **Cola de tareas de proceso explícita**, no llamadas directas entre
  agentes. El Bus asigna automáticamente "crear propuesta" → "responder"
  → "integrar respuestas" como tareas rastreables por dominio, en vez de
  que un agente simplemente invoque a otro. Esto es lo que hace que el
  sistema sea auditable: en cualquier momento se puede preguntar "¿qué
  tarea de gobernanza tiene pendiente cada dominio?".

- **El Arquitecto Principal no es un dominio del catálogo.** No posee
  decisiones de producto; solo resuelve escalaciones cuando, tras
  reformular la propuesta, sigue sin haber acuerdo real. Su resolución es
  vinculante y final (no se re-escala), y el RDO distingue explícitamente
  un acuerdo por consenso de uno resuelto por arbitraje.

- **El RDO es el registro de la memoria organizacional**, no solo un log
  de ejecución — incluye la justificación del propietario, las respuestas
  de cada participante, y (si aplica) la nota del Arquitecto. Limitación
  conocida: el archivo se escribe en el momento del cierre y no se
  actualiza cuando la DO pasa después a "implementada" — es un detalle de
  refresco pendiente, no del mecanismo.

## 5. Qué corre hoy (verificado)

**`examples/reservacion_multihotel.py`** — CO con dos DO compartidas
(`relacion_hotel_habitacion`, `modelo_disponibilidad`), demuestra: PMS
propone, CMS y API participan, se cierra con acuerdo, se emiten los RDO,
las tareas de implementación se generan y ejecutan, y una tarea de WEB
que estaba bloqueada esperando la decisión se desbloquea en el momento
exacto en que se registra el RDO — mientras el trabajo independiente de
CMS y WEB nunca se detuvo.

**`examples/escalacion_arquitecto.py`** — CO con una DO *exclusiva*
(`identidad_unica_habitacion`: PMS cierra pese a la objeción de API, sin
veto) y una DO *compartida* que sí llega a desacuerdo real
(`modelo_tarifas`: PMS propone, API objeta, PMS reformula, API sigue sin
aceptar, PMS escala, y el Arquitecto Principal resuelve de forma
vinculante).

Ambos escritos con `python3 examples/<archivo>.py` desde la raíz del
repo (requiere `pip install -r requirements.txt`, solo PyYAML).

## 6. Nota sobre el push a GitHub

La integración de Claude (GitHub App autorizada) tiene acceso de
**lectura** a este repo pero no de **escritura** — confirmado con git
directo, con el token de la sesión, y con la API de GitHub; ni
desconectar/reconectar desde Claude ni revocar/reautorizar desde GitHub lo
resolvió. Mientras eso no se arregle (habría que reportarlo a soporte de
Anthropic), el flujo de trabajo es: yo preparo los cambios y genero un
`git bundle`, te lo mando como archivo, y tú lo aplicas con tus propias
credenciales (que sí tienen permiso completo):

```bash
cd ruta/a/tu/carpeta/empresa
git pull ../nombre-del-bundle.bundle claude/ai-agents-coordination-system-masalg
git push origin claude/ai-agents-coordination-system-masalg
```

## 7. Qué falta / próximos pasos posibles

- Probar una decisión de tipo **organizacional** (afecta a "Todos" los
  dominios) en un ejemplo — por ahora solo se probaron exclusiva y
  compartida.
- El salto grande: conectar el Bus a **agentes de IA reales** (que un LLM
  decida qué proponer/responder) en vez de las llamadas escritas a mano
  de los ejemplos actuales.
- Corregir que el RDO en archivo no se actualiza cuando la DO pasa de
  "cerrada" a "implementada".
- Si se retoma este proyecto desde una sesión de Claude Code local (VS
  Code, con la carpeta `empresa` abierta): esa sesión puede leer todo este
  repo directamente y **sí tiene permiso para hacer push** con tus propias
  credenciales — se acaba el rodeo de bundles.
