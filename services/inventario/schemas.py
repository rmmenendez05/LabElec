from __future__ import annotations
from datetime import date
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field

from inventario.model import EstadoMaterial, Material
from turnos.model import MaterialRequerido

_ENTRADA = ConfigDict(extra="forbid", str_strip_whitespace=True)


class MaterialCreate(BaseModel):
    model_config = _ENTRADA
    nombre: str = Field(min_length=1, max_length=120)
    categoria: str = Field(min_length=1, max_length=60)
    ubicacion: str = Field(min_length=1, max_length=120)
    cantidad: int = Field(ge=0)
    stock_minimo: int = Field(default=0, ge=0)
    descripcion: str | None = None


class MaterialUpdate(BaseModel):
    model_config = _ENTRADA
    nombre: str | None = Field(default=None, min_length=1, max_length=120)
    categoria: str | None = Field(default=None, min_length=1, max_length=60)
    ubicacion: str | None = Field(default=None, min_length=1, max_length=120)
    cantidad: int | None = Field(default=None, ge=0)
    stock_minimo: int | None = Field(default=None, ge=0)
    descripcion: str | None = None


class MaterialPublico(BaseModel):
    """Material con los campos calculados ``disponible`` y ``estado``."""
    id: str
    nombre: str
    categoria: str
    ubicacion: str
    cantidad: int
    defectuosos: int
    prestados: int
    stock_minimo: int
    descripcion: str | None
    activo: bool
    disponible: int
    estado: EstadoMaterial

    @classmethod
    def de(cls, m: Material) -> MaterialPublico:
        return cls(**m.model_dump(), disponible=m.disponible, estado=m.estado)


class CantidadRequest(BaseModel):
    model_config = _ENTRADA
    cantidad: int = Field(ge=1)
    descripcion: str | None = None


class ReporteCreate(BaseModel):
    model_config = _ENTRADA
    cantidad: int = Field(default=1, ge=1)
    descripcion: str = Field(min_length=1)


class ResolverReporteRequest(BaseModel):
    model_config = _ENTRADA
    confirmar: bool


class PrestamoCreate(BaseModel):
    model_config = _ENTRADA
    material_id: str
    usuario_id: str
    cantidad: int = Field(ge=1)
    fecha_devolucion_prevista: date | None = None
    observaciones: str | None = None


class DevolucionRequest(BaseModel):
    model_config = _ENTRADA
    defectuosos: int = Field(default=0, ge=0)
    observaciones: str | None = None


class MotivoAviso(StrEnum):
    STOCK_BAJO = "STOCK_BAJO"
    AGOTADO = "AGOTADO"
    INSUFICIENTE_PARA_ASIGNATURA = "INSUFICIENTE_PARA_ASIGNATURA"


class AvisoStock(BaseModel):
    material: MaterialPublico
    motivos: list[MotivoAviso]
    asignaturas: list[str] = Field(default_factory=list, description="Ids de asignaturas afectadas")


class NecesidadesAsignatura(BaseModel):
    asignatura_id: str
    materiales: list[MaterialRequerido]


class NecesidadesRequest(BaseModel):
    model_config = _ENTRADA
    materiales: list[MaterialRequerido]
