from __future__ import annotations
from enum import StrEnum
from datetime import datetime
from typing import TYPE_CHECKING, Literal
from uuid import UUID
from pydantic import BaseModel, EmailStr, Field

if TYPE_CHECKING:
    from auth.permisos import Permiso
    from auth.schemas import UsuarioPublico

# Estados
class Role(StrEnum):
    ADMIN = "ADMIN"
    PROFESOR = "PROFESOR"
    ALUMNO = "ALUMNO"

class AdminType(StrEnum):
    TECNICO = "TECNICO"
    RESPONSABLE = "RESPONSABLE"

# Modelos de la bbdd.
class User(BaseModel):
    id: UUID
    email: EmailStr
    nombre: str
    apellidos: str
    password_hash: str
    rol: Role
    activo: bool = True
    creado_en: datetime
    ultimo_acceso: datetime | None = None

    def nombre_completo(self) -> str:
        return f"{self.nombre} {self.apellidos}".strip()

    def tiene_permiso(self, p: Permiso) -> bool:
        from auth.permisos import PoliticaAcceso
        return PoliticaAcceso.tiene_permiso(self.rol, p)

    def to_publico(self) -> UsuarioPublico:
        from auth.schemas import UsuarioPublico
        return UsuarioPublico.model_validate(self.model_dump(mode="json"))

class Administrador(User):
    rol: Literal[Role.ADMIN] = Role.ADMIN  # pyright: ignore[reportIncompatibleVariableOverride]
    tipo: AdminType

class Profesor(User):
    rol: Literal[Role.PROFESOR] = Role.PROFESOR  # pyright: ignore[reportIncompatibleVariableOverride]
    departamento: str | None = None
    asignaturas_ids: list[str] = Field(default_factory=list)

    def imparte(self, asig_id: str) -> bool:
        return asig_id in self.asignaturas_ids

class Alumno(User):
    rol: Literal[Role.ALUMNO] = Role.ALUMNO  # pyright: ignore[reportIncompatibleVariableOverride]
    grupo_id: str
    curso: str | None = None
