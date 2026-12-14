from __future__ import annotations
from datetime import datetime
from enum import StrEnum

from pydantic import BaseModel, Field

from core.repository import nuevo_id


class EstadoPuesto(StrEnum):
    LIBRE = "LIBRE"
    OCUPADO = "OCUPADO"
    RESERVADO = "RESERVADO"
    AVERIADO = "AVERIADO"


class EstadoIncidencia(StrEnum):
    NOTIFICADA = "NOTIFICADA"
    EN_PARTE = "EN_PARTE"
    RESUELTA = "RESUELTA"
    DESCARTADA = "DESCARTADA"


class EstadoParte(StrEnum):
    ABIERTO = "ABIERTO"
    EN_REPARACION = "EN_REPARACION"
    CERRADO = "CERRADO"


class Prioridad(StrEnum):
    BAJA = "BAJA"
    MEDIA = "MEDIA"
    ALTA = "ALTA"


class Puesto(BaseModel):
    id: str = Field(default_factory=nuevo_id)
    codigo: str = Field(min_length=1)
    nombre: str | None = None
    fila: int = Field(ge=0)
    columna: int = Field(ge=0)
    equipos: list[str] = Field(default_factory=list)
    # Estado base: el mapa calcula OCUPADO / RESERVADO a partir de turnos y reservas.
    estado: EstadoPuesto = EstadoPuesto.LIBRE
    activo: bool = True
    observaciones: str | None = None

    @property
    def disponible(self) -> bool:
        """Se puede asignar a un turno o reserva."""
        return self.activo and self.estado != EstadoPuesto.AVERIADO


class Incidencia(BaseModel):
    id: str = Field(default_factory=nuevo_id)
    puesto_id: str
    autor_id: str
    descripcion: str = Field(min_length=1)
    estado: EstadoIncidencia = EstadoIncidencia.NOTIFICADA
    parte_id: str | None = None
    creada_en: datetime

    def es_de(self, usuario_id: str) -> bool:
        return self.autor_id == str(usuario_id)


class ParteIncidente(BaseModel):
    id: str = Field(default_factory=nuevo_id)
    puesto_id: str
    titulo: str = Field(min_length=1)
    descripcion: str = ""
    prioridad: Prioridad = Prioridad.MEDIA
    estado: EstadoParte = EstadoParte.ABIERTO
    incidencias_ids: list[str] = Field(default_factory=list)
    abierto_por: str
    abierto_en: datetime
    tecnico_id: str | None = None
    puesto_inhabilitado: bool = True
    resolucion: str | None = None
    cerrado_en: datetime | None = None

    @property
    def abierto(self) -> bool:
        return self.estado != EstadoParte.CERRADO
