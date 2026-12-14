"""Errores del módulo de autenticación (especializan los de ``core.errors``)."""
from core.errors import (
    ApiError,
    Conflicto,
    DatosInvalidos,
    NoAutenticado,
    NoEncontrado,
    OperacionNoPermitida,
    PermisoDenegado,
)

AuthError = ApiError  # compatibilidad: todos los errores del módulo son ApiError


class CredencialesInvalidas(NoAutenticado):
    detalle = "Email o contraseña incorrectos"


class TokenInvalido(NoAutenticado):
    detalle = "Token inválido o caducado"


class CuentaDesactivada(PermisoDenegado):
    detalle = "La cuenta está desactivada"


class UsuarioNoEncontrado(NoEncontrado):
    detalle = "Usuario no encontrado"


class EmailYaRegistrado(Conflicto):
    detalle = "El email ya está registrado"


class PasswordIncorrecta(OperacionNoPermitida):
    detalle = "La contraseña actual no es correcta"


__all__ = [
    "AuthError", "CredencialesInvalidas", "CuentaDesactivada", "DatosInvalidos", "EmailYaRegistrado",
    "NoAutenticado", "OperacionNoPermitida", "PasswordIncorrecta", "PermisoDenegado", "TokenInvalido",
    "UsuarioNoEncontrado",
]
