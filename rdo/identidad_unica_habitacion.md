# Registro de Decisión Organizacional

**Cambio Organizacional:** CO-002
**Decisión organizacional:** identidad_unica_habitacion  (exclusiva)
**Dominio propietario:** PMS
**Dominios participantes:** API

## Cambio recibido
Dos hoteles hermanos listan la misma habitación física con IDs distintos.

## Acuerdo alcanzado
El identificador único de habitación lo asigna PMS de forma centralizada, sin importar cuántos hoteles la listen.

### Justificación del propietario
Es un problema de identidad de datos que vive enteramente en el dominio de PMS.

### Respuestas de los participantes
- **API** → no_acepto: Fusionar IDs de habitación rompe las reservaciones ya confirmadas que referencian el ID viejo.

## Decisión final
El ID centralizado se asigna a partir de hoy; los IDs viejos quedan como alias de solo lectura para reservaciones existentes.

## Impacto por dominio
- **PMS**: asignar el ID centralizado y mantener la tabla de alias.
- **API**: resolver alias a ID centralizado de forma transparente para reservaciones existentes.

**Estado:** cerrada
**Cerrada:** 2026-08-09T22:42:00.632601+00:00
