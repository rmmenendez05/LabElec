from __future__ import annotations
from datetime import date, datetime
from enum import StrEnum

from pydantic import BaseModel, Field, model_validator

from core.repository import nuevo_id


class EstadoMaterial(StrEnum):
    """No se guarda: se calcula a partir de las unidades disponibles."""
    DISPONIBLE = "DISPONIBLE"
    STOCK_BAJO = "STOCK_BAJO"
    AGOTADO = "AGOTADO"


class EstadoPrestamo(StrEnum):
    ACTIVO = "ACTIVO"
    DEVUELTO = "DEVUELTO"


class EstadoReporte(StrEnum):
    PENDIENTE = "PENDIENTE"
    CONFIRMADO = "CONFIRMADO"
    DESCARTADO = "DESCARTADO"


class Material(BaseModel):
    id: str = Field(default_factory=nuevo_id)
    nombre: str = Field(min_length=1)
    categoria: str = Field(min_length=1)
    ubicacion: str = Field(min_length=1)
    cantidad: int = Field(ge=0, description="Unidades totales")
    defectuosos: int = Field(default=0, ge=0)
    prestados: int = Field(default=0, ge=0)
    stock_minimo: int = Field(default=0, ge=0)
    descripcion: str | None = None
    activo: bool = True

    @model_validator(mode="after")
    def _unidades_coherentes(self):
        if self.defectuosos + self.prestados > self.cantidad:
            raise ValueError("defectuosos + prestados no puede superar la cantidad total")
        return self

    @property
    def disponible(self) -> int:
        return self.cantidad - self.defectuosos - self.prestados

    @property
    def estado(self) -> EstadoMaterial:
        if self.disponible == 0:
            return EstadoMaterial.AGOTADO
        if self.disponible <= self.stock_minimo:
            return EstadoMaterial.STOCK_BAJO
        return EstadoMaterial.DISPONIBLE


class Prestamo(BaseModel):
    id: str = Field(default_factory=nuevo_id)
    material_id: str
    usuario_id: str
    cantidad: int = Field(ge=1)
    estado: EstadoPrestamo = EstadoPrestamo.ACTIVO
    fecha_prestamo: datetime
    fecha_devolucion_prevista: date | None = None
    fecha_devolucion: datetime | None = None
    registrado_por: str
    observaciones: str | None = None
    defectuosos_devueltos: int = Field(default=0, ge=0)


class ReporteDefecto(BaseModel):
    id: str = Field(default_factory=nuevo_id)
    material_id: str
    autor_id: str
    cantidad: int = Field(ge=1)
    descripcion: str = Field(min_length=1)
    estado: EstadoReporte = EstadoReporte.PENDIENTE
    creado_en: datetime
    resuelto_por: str | None = None
    resuelto_en: datetime | None = None
