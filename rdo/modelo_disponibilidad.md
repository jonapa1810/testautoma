# Registro de Decisión Organizacional

**Cambio Organizacional:** CO-001
**Decisión organizacional:** modelo_disponibilidad  (compartida)
**Dominio propietario:** PMS
**Dominios participantes:** API

## Cambio recibido
La disponibilidad se calculaba por hotel; ahora una habitación puede tener disponibilidad compartida entre hoteles.

## Acuerdo alcanzado
El cálculo de disponibilidad se hace por habitación, no por hotel.

### Justificación del propietario
Consecuencia directa del nuevo modelo Hotel↔Habitación.

### Respuestas de los participantes
- **API** → acepto: El endpoint de disponibilidad puede aceptar múltiples hotel_id sin cambiar su forma de respuesta.

## Decisión final
La disponibilidad se calcula por habitación y se proyecta a cada hotel asociado.

## Impacto por dominio
- **PMS**: recalcular disponibilidad a nivel de habitación.
- **API**: exponer disponibilidad por habitación en el endpoint existente.

**Estado:** cerrada
**Cerrada:** 2026-08-09T20:54:46.946725+00:00
