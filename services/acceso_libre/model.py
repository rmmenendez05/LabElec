from __future__ import annotations
from datetime import date, datetime
from enum import StrEnum

from pydantic import Field

from core.horario import FranjaHoraria
from core.repository import nuevo_id
from pydantic import BaseModel


class EstadoReserva(StrEnum):
    ACTIVA = "ACTIVA"
    CANCELADA = "CANCELADA"


class FranjaLibre(FranjaHoraria):
    """Franja semanal en la que el laboratorio está abierto sin clase."""
    id: str = Field(default_factory=nuevo_id)
    aforo_maximo: int = Field(ge=1)
    activa: bool = True
    descripcion: str | None = None


class Reserva(BaseModel):
    """Plaza (o puesto) reservada por un alumno en una fecha concreta de una franja."""
    id: str = Field(default_factory=nuevo_id)
    franja_id: str
    fecha: date
    alumno_id: str
    puesto_id: str | None = None
    estado: EstadoReserva = EstadoReserva.ACTIVA
    creada_en: datetime
    cancelada_en: datetime | None = None

    def es_de(self, alumno_id: str) -> bool:
        return self.alumno_id == str(alumno_id)
