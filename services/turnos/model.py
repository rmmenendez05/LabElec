from __future__ import annotations

from pydantic import BaseModel, Field

from core.horario import FranjaHoraria
from core.repository import nuevo_id


class MaterialRequerido(BaseModel):
    """Material que necesita una asignatura (lo gestiona el módulo de inventario)."""
    material_id: str
    cantidad: int = Field(ge=1)


class Asignatura(BaseModel):
    id: str = Field(default_factory=nuevo_id)
    codigo: str = Field(min_length=1)
    nombre: str = Field(min_length=1)
    curso: str | None = None
    materiales_requeridos: list[MaterialRequerido] = Field(default_factory=list)


class Grupo(BaseModel):
    id: str = Field(default_factory=nuevo_id)
    nombre: str = Field(min_length=1)
    asignatura_id: str


class Turno(FranjaHoraria):
    """Turno fijo semanal de una asignatura y grupo con un profesor."""
    id: str = Field(default_factory=nuevo_id)
    asignatura_id: str
    grupo_id: str
    profesor_id: str
    puestos_ids: list[str] = Field(default_factory=list)

    def es_de(self, profesor_id: str) -> bool:
        return self.profesor_id == str(profesor_id)
