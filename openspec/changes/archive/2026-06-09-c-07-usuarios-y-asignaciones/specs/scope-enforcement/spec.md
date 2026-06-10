## ADDED Requirements

### Requirement: require_permission supports alcance='propio'
The `require_permission()` dependency factory SHALL accept an optional parameter `ownership_check: Callable[[Request, uuid.UUID], bool] | None`. When the required permission has `alcance='propio'` in the `RolPermiso` matrix, the dependency SHALL:
1. Resolve effective permissions (via GAP-1 new resolution)
2. Check membership of the required permission code
3. If the permission is found AND its alcance is `propio`, invoke `ownership_check(request, current_user.id)` 
4. If `ownership_check` returns False, raise HTTPException(403)
5. If `ownership_check` is not provided but alcance is `propio`, deny with 403 (fail-closed)

#### Scenario: Endpoint with scope enforcement
- **WHEN** a PROFESOR calls `GET /api/v1/mis-datos` protected by `require_permission("calificaciones:importar", ownership_check=lambda req, uid: resource_owner == uid)`
- **THEN** the system verifies the user has the permission AND the resource owner matches

#### Scenario: Alcance propio without ownership check denies
- **WHEN** `require_permission("calificaciones:importar")` is used without `ownership_check` but the permission has alcance='propio'
- **THEN** the system returns 403 Forbidden

#### Scenario: Admin with alcance general bypasses ownership check
- **WHEN** an ADMIN (whose RolPermiso has alcance='general' for the same permission) calls the same endpoint
- **THEN** the system allows access without invoking ownership_check (the permission is present with general scope)
