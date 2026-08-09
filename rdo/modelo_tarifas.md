# Registro de Decisión Organizacional

**Cambio Organizacional:** CO-002
**Decisión organizacional:** modelo_tarifas  (compartida)
**Dominio propietario:** PMS
**Dominios participantes:** API

## Cambio recibido
Cada hotel hermano fija su propia tarifa para la misma habitación física.

## Acuerdo alcanzado
Cada hotel sigue fijando su tarifa; PMS agrega un 'precio_referencia' de solo lectura para comparar disponibilidad entre hermanos, sin tocar 'precio_lista'.

### Justificación del propietario
Preserva el contrato existente; solo agrega un campo nuevo, no reemplaza el actual.

### Respuestas de los participantes
- **API** → no_acepto: Un campo adicional en el mismo recurso igual obliga a versionar el contrato público; el costo de mantenimiento es el mismo que centralizar la tarifa.

## Resuelto por el Arquitecto Principal
La necesidad de PMS —comparar disponibilidad entre hermanos— es real y no tiene alternativa dentro de su dominio. El costo de versionado que señala API es válido pero manejable con una ventana de deprecación; no justifica bloquear la decisión indefinidamente.

## Decisión final
Se agrega 'precio_referencia' de solo lectura, como propuso PMS. API versiona su contrato (v2) pero mantiene v1 sin cambios durante dos ciclos de deprecación.

## Impacto por dominio
- **PMS**: calcular y publicar 'precio_referencia' junto al precio de cada hotel.
- **API**: publicar el contrato v2 con 'precio_referencia'; mantener v1 vigente durante la transición.

**Estado:** cerrada
**Cerrada:** 2026-08-09T22:42:00.633538+00:00
