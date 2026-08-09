# Registro de Decisión Organizacional

**Cambio Organizacional:** CO-001
**Decisión organizacional:** relacion_hotel_habitacion  (compartida)
**Dominio propietario:** PMS
**Dominios participantes:** CMS, API

## Cambio recibido
Ventas quiere vender la misma habitación física bajo dos marcas/hoteles.

## Acuerdo alcanzado
Una Habitación pasa a tener una lista de Hoteles asociados en vez de uno solo.

### Justificación del propietario
Es un cambio de modelo de datos que vive en PMS.

### Respuestas de los participantes
- **CMS** → acepto: El modelo de contenido referencia habitaciones por id; una lista de hoteles no rompe esa referencia.
- **API** → acepto: El contrato ya versiona por reservación; podemos extenderlo sin romper a consumidores existentes.

## Decisión final
Habitación tendrá 'hoteles: []'; el contrato de API expone 'estadias' en vez de 'hotel_id' singular.

## Impacto por dominio
- **PMS**: migrar el modelo de Habitación a lista de Hoteles.
- **CMS**: actualizar referencias de contenido a habitación (sin cambio de esquema).
- **API**: versionar el contrato para exponer 'estadias' manteniendo compatibilidad.
- **WEB**: actualizar la pantalla de búsqueda para mostrar los hoteles de una habitación.

**Estado:** cerrada
**Cerrada:** 2026-08-09T20:54:46.945367+00:00
