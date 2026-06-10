"""CarreraRepository — tenant-scoped CRUD for Carrera entities.

Inherits from ``BaseRepository[Carrera]`` which provides:
- ``get()``, ``get_many()`` — tenant-scoped, soft-delete-aware queries
- ``create()``, ``update()`` — with tenant validation
- ``soft_delete()`` — sets ``deleted_at``
"""

from __future__ import annotations

from app.models.carrera import Carrera
from app.repositories.base import BaseRepository


class CarreraRepository(BaseRepository[Carrera]):
    """Repository for ``Carrera`` entities with full tenant isolation."""

    @property
    def _model(self) -> type[Carrera]:
        return Carrera


__all__ = [
    "CarreraRepository",
]
