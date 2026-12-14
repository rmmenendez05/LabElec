from __future__ import annotations
from datetime import time

from pydantic import BaseModel, ConfigDict, Field

from core.horario import DiaSemana, FranjaHoraria
from turnos.model import Turno

_ENTRADA = ConfigDict(extra="forbid", str_strip_whitespace=True)


# ---------------------------------------------------------------------- #
# Asignaturas y grupos
# ---------------------------------------------------------------------- #
class AsignaturaCreate(BaseModel):
    model_config = _ENTRADA
    codigo: str = Field(min_length=1, max_length=20)
    nombre: str = Field(min_length=1, max_length=120)
    curso: str | None = None


class AsignaturaUpdate(BaseModel):
    model_config = _ENTRADA
    codigo: str | None = Field(default=None, min_length=1, max_length=20)
    nombre: str | None = Field(default=None, min_length=1, max_length=120)
    curso: str | None = None


class GrupoCreate(BaseModel):
    model_config = _ENTRADA
    nombre: str = Field(min_length=1, max_length=60)
    asignatura_id: str


class GrupoUpdate(BaseModel):
    model_config = _ENTRADA
    nombre: str | None = Field(default=None, min_length=1, max_length=60)
    asignatura_id: str | None = None


# ---------------------------------------------------------------------- #
# Turnos
# ---------------------------------------------------------------------- #
class TurnoCreate(FranjaHoraria):
    model_config = _ENTRADA
    asignatura_id: str
    grupo_id: str
    # Si lo crea un profesor y no lo indica, es él mismo.
    profesor_id: str | None = None
    puestos_ids: list[str] = Field(default_factory=list)


class TurnoUpdate(BaseModel):
    """PATCH parcial: el resultado se valida completo en el servicio."""
    model_config = _ENTRADA
    asignatura_id: str | None = None
    grupo_id: str | None = None
    profesor_id: str | None = None
    dia: DiaSemana | None = None
    hora_inicio: time | None = None
    hora_fin: time | None = None


class AsignarPuestosRequest(BaseModel):
    model_config = _ENTRADA
    puestos_ids: list[str]


class TurnoDetalle(Turno):
    """Turno con los nombres resueltos, para pintar el calendario."""
    asignatura_nombre: str | None = None
    grupo_nombre: str | None = None
    profesor_nombre: str | None = None


CalendarioSemanal = dict[DiaSemana, list[TurnoDetalle]]
