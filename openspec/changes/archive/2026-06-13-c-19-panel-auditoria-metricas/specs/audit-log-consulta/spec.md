# audit-log-consulta Specification — Delta

## ADDED Requirements

### Requirement: GET /api/v1/audit-log SHALL support estado_actividad filter

The existing `GET /api/v1/audit-log` endpoint SHALL be extended with an additional optional query parameter:
- `estado_actividad`: Filter by the actor's user account status (`activo` or `inactivo`).

When this filter is present:
- `estado_actividad=activo`: only entries whose `actor_id` corresponds to a user with `activo=true` are returned.
- `estado_actividad=inactivo`: only entries whose `actor_id` corresponds to a user with `activo=false` are returned.
- When omitted, no user status filter is applied (existing behavior is preserved).
- The filter requires a JOIN with the `user` table on `audit_log.actor_id = user.id`.
- This filter is combined with existing filters (accion, actor_id, desde, hasta) using AND logic.

No changes to the response schema or pagination behavior.

#### Scenario: Filter by active users
- **WHEN** calling `GET /api/v1/audit-log?estado_actividad=activo`
- **THEN** only entries whose actor has `activo=true` are returned
- **AND** entries by inactive users are excluded

#### Scenario: Filter by inactive users
- **WHEN** calling `GET /api/v1/audit-log?estado_actividad=inactivo`
- **THEN** only entries whose actor has `activo=false` are returned

#### Scenario: Combined with other filters
- **WHEN** calling `GET /api/v1/audit-log?estado_actividad=activo&accion=CALIFICACIONES_IMPORTAR`
- **THEN** only entries matching BOTH filters are returned
