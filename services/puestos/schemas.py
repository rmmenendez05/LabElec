from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from puestos.model import EstadoParte, EstadoPuesto, Prioridad, Puesto

_ENTRADA = ConfigDict(extra="forbid", str_strip_whitespace=True)


class PuestoCreate(BaseModel):
    model_config = _ENTRADA
    codigo: str = Field(min_length=1, max_length=20)
    nombre: str | None = None
    fila: int = Field(ge=0)
    columna: int = Field(ge=0)
    equipos: list[str] = Field(default_factory=list)
    observaciones: str | None = None


class PuestoUpdate(BaseModel):
    model_config = _ENTRADA
    codigo: str | None = Field(default=None, min_length=1, max_length=20)
    nombre: str | None = None
    fila: int | None = Field(default=None, ge=0)
    columna: int | None = Field(default=None, ge=0)
    equipos: list[str] | None = None
    observaciones: str | None = None


class CambioEstadoRequest(BaseModel):
    model_config = _ENTRADA
    estado: EstadoPuesto


class PuestoEnMapa(BaseModel):
    puesto: Puesto
    estado_actual: EstadoPuesto
    turno_id: str | None = None
    reserva_id: str | None = None


class IncidenciaCreate(BaseModel):
    model_config = _ENTRADA
    puesto_id: str
    descripcion: str = Field(min_length=1, max_length=1000)


class ParteCreate(BaseModel):
    model_config = _ENTRADA
    puesto_id: str
    titulo: str = Field(min_length=1, max_length=120)
    descripcion: str = ""
    prioridad: Prioridad = Prioridad.MEDIA
    incidencias_ids: list[str] = Field(default_factory=list)
    inhabilitar_puesto: bool = True


class ParteUpdate(BaseModel):
    model_config = _ENTRADA
    estado: EstadoParte | None = None
    prioridad: Prioridad | None = None
    tecnico_id: str | None = None
    descripcion: str | None = None


class CerrarParteRequest(BaseModel):
    model_config = _ENTRADA
    resolucion: str = Field(min_length=1, max_length=2000)
