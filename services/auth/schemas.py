"""DTOs de entrada y salida de la API (no se guardan en la base de datos)."""
from __future__ import annotations
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from auth.model import Role

# bcrypt solo usa los primeros 72 bytes de la contraseña (y bcrypt>=5 rechaza más).
_PASSWORD_MAX_BYTES = 72


def _validar_password(v: str) -> str:
    if len(v.encode("utf-8")) > _PASSWORD_MAX_BYTES:
        raise ValueError(f"La contraseña no puede ocupar más de {_PASSWORD_MAX_BYTES} bytes")
    return v


# Los modelos de entrada rechazan campos desconocidos (422): así nadie cuela un "rol".
# Sin str_strip_whitespace: recortaría también las contraseñas (el login por formulario no las recorta).
_ENTRADA = ConfigDict(extra="forbid")


# ---------------------------------------------------------------------- #
# Entrada
# ---------------------------------------------------------------------- #
class RegistroAlumnoRequest(BaseModel):
    model_config = _ENTRADA
    email: EmailStr
    password: str = Field(min_length=8)
    nombre: str = Field(min_length=1)
    apellidos: str = Field(min_length=1)
    grupo_id: str = Field(min_length=1)
    curso: str | None = None

    validar_password = field_validator("password")(_validar_password)


class CrearUsuarioRequest(BaseModel):
    model_config = _ENTRADA
    email: EmailStr
    password_temporal: str = Field(min_length=8)
    nombre: str = Field(min_length=1)
    apellidos: str = Field(min_length=1)
    rol: Role
    # Campos propios del rol: {"tipo": "TECNICO"} para ADMIN,
    # {"departamento": ..., "asignaturas_ids": [...]} para PROFESOR,
    # {"grupo_id": ..., "curso": ...} para ALUMNO.
    datos_rol: dict[str, Any] = Field(default_factory=dict)

    validar_password = field_validator("password_temporal")(_validar_password)


class ActualizarPerfilRequest(BaseModel):
    """PATCH /auth/me: el propio usuario solo puede cambiar su nombre."""
    model_config = _ENTRADA
    nombre: str | None = Field(default=None, min_length=1)
    apellidos: str | None = Field(default=None, min_length=1)


class ActualizarUsuarioRequest(BaseModel):
    """PATCH /users/{id}: el administrador puede cambiar datos y rol."""
    model_config = _ENTRADA
    email: EmailStr | None = None
    nombre: str | None = Field(default=None, min_length=1)
    apellidos: str | None = Field(default=None, min_length=1)
    rol: Role | None = None
    datos_rol: dict[str, Any] = Field(default_factory=dict)


class CambioPasswordRequest(BaseModel):
    model_config = _ENTRADA
    password_actual: str
    password_nueva: str = Field(min_length=8)

    validar_password = field_validator("password_nueva")(_validar_password)


class EstadoRequest(BaseModel):
    model_config = _ENTRADA
    activo: bool


# ---------------------------------------------------------------------- #
# Salida
# ---------------------------------------------------------------------- #
class UsuarioPublico(BaseModel):
    """Usuario sin ``password_hash``: lo único que sale por la API."""
    id: str
    email: str
    nombre: str
    apellidos: str
    rol: Role
    activo: bool


class TokenPayload(BaseModel):
    sub: str
    rol: Role
    scopes: list[str]
    iat: int
    exp: int
    jti: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_in: int
    usuario: UsuarioPublico


class ResetPasswordResponse(BaseModel):
    password_temporal: str
