"""
Errores de dominio comunes a todos los módulos.

Los servicios lanzan estas excepciones sin depender de FastAPI; ``main.py``
registra un único manejador que las convierte en ``{"detail": ...}`` con su código.
"""


class ApiError(Exception):
    status_code = 400
    detalle = "Petición no válida"
    headers: dict[str, str] | None = None

    def __init__(self, detalle: str | None = None):
        self.detalle = detalle or self.detalle
        super().__init__(self.detalle)


class OperacionNoPermitida(ApiError):
    status_code = 400
    detalle = "Operación no permitida"


class NoAutenticado(ApiError):
    status_code = 401
    detalle = "No autenticado"
    headers = {"WWW-Authenticate": "Bearer"}


class PermisoDenegado(ApiError):
    status_code = 403
    detalle = "No tienes permiso para realizar esta acción"


class NoEncontrado(ApiError):
    status_code = 404
    detalle = "Recurso no encontrado"


class Conflicto(ApiError):
    status_code = 409
    detalle = "Conflicto con el estado actual"


class DatosInvalidos(ApiError):
    status_code = 422
    detalle = "Datos no válidos"


def resumen_validacion(e) -> str:
    """Resume un ``pydantic.ValidationError`` en un texto legible."""
    return "; ".join(
        f"{'.'.join(str(p) for p in err['loc']) or 'datos'}: {err['msg']}" for err in e.errors()
    )


def validar(modelo, datos: dict):
    """``modelo.model_validate(datos)`` pero con ``DatosInvalidos`` (422) si falla."""
    from pydantic import ValidationError
    try:
        return modelo.model_validate(datos)
    except ValidationError as e:
        raise DatosInvalidos(resumen_validacion(e)) from e
