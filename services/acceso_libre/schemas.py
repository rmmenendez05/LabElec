from __future__ import annotations
from datetime import date, time

from pydantic import BaseModel, ConfigDict, Field

from core.horario import DiaSemana, FranjaHoraria
from acceso_libre.model import FranjaLibre

_ENTRADA = ConfigDict(extra="forbid", str_strip_whitespace=True)


class FranjaCreate(FranjaHoraria):
    model_config = _ENTRADA
    aforo_maximo: int = Field(ge=1)
    descripcion: str | None = None
    activa: bool = True


class FranjaUpdate(BaseModel):
    model_config = _ENTRADA
    dia: DiaSemana | None = None
    hora_inicio: time | None = None
    hora_fin: time | None = None
    aforo_maximo: int | None = Field(default=None, ge=1)
    descripcion: str | None = None
    activa: bool | None = None


class ReservaCreate(BaseModel):
    model_config = _ENTRADA
    franja_id: str
    fecha: date
    puesto_id: str | None = None


class AsignarPuestoRequest(BaseModel):
    model_config = _ENTRADA
    puesto_id: str | None


class Disponibilidad(BaseModel):
    franja: FranjaLibre
    fecha: date
    aforo_maximo: int
    plazas_ocupadas: int
    plazas_libres: int
    puestos_libres: list[str]
