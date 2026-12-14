"""Días de la semana y franjas horarias, compartidos por turnos, acceso libre y puestos."""
from __future__ import annotations
from datetime import date, time
from enum import StrEnum

from pydantic import BaseModel, model_validator


class DiaSemana(StrEnum):
    LUNES = "LUNES"
    MARTES = "MARTES"
    MIERCOLES = "MIERCOLES"
    JUEVES = "JUEVES"
    VIERNES = "VIERNES"

    @property
    def orden(self) -> int:
        return list(DiaSemana).index(self)

    @classmethod
    def de_fecha(cls, fecha: date) -> DiaSemana | None:
        """Día de la semana de una fecha; ``None`` en fin de semana."""
        dias = list(cls)
        return dias[fecha.weekday()] if fecha.weekday() < len(dias) else None


def solapan(ini_a: time, fin_a: time, ini_b: time, fin_b: time) -> bool:
    """Dos intervalos [ini, fin) se solapan. 9-10 y 10-11 no se solapan."""
    return ini_a < fin_b and ini_b < fin_a


def hhmm(t: time) -> str:
    return t.strftime("%H:%M")


class FranjaHoraria(BaseModel):
    """Mixin: un día de la semana y un intervalo de horas válido."""

    dia: DiaSemana
    hora_inicio: time
    hora_fin: time

    @model_validator(mode="after")
    def _inicio_antes_que_fin(self):
        if self.hora_fin <= self.hora_inicio:
            raise ValueError("hora_fin debe ser posterior a hora_inicio")
        return self

    def solapa_con(self, otra: FranjaHoraria) -> bool:
        return self.dia == otra.dia and solapan(self.hora_inicio, self.hora_fin, otra.hora_inicio, otra.hora_fin)

    def cubre(self, hora: time) -> bool:
        return self.hora_inicio <= hora < self.hora_fin

    def texto(self) -> str:
        return f"{self.dia} {hhmm(self.hora_inicio)}-{hhmm(self.hora_fin)}"
