from __future__ import annotations
from datetime import date

from core.horario import DiaSemana
from core.repository import Repository
from acceso_libre.model import EstadoReserva, FranjaLibre, Reserva


class FranjaRepository(Repository[FranjaLibre]):
    COLECCION = "franjas_libres"
    MODELO = FranjaLibre

    def activas_del_dia(self, dia: DiaSemana) -> list[FranjaLibre]:
        return self.listar(dia=dia, activa=True)


class ReservaRepository(Repository[Reserva]):
    COLECCION = "reservas"
    MODELO = Reserva

    def activas(self, franja_id: str, fecha: date) -> list[Reserva]:
        return self.listar(franja_id=franja_id, fecha=fecha, estado=EstadoReserva.ACTIVA)

    def activas_en_fecha(self, fecha: date) -> list[Reserva]:
        return self.listar(fecha=fecha, estado=EstadoReserva.ACTIVA)

    def activas_desde(self, franja_id: str, desde: date) -> list[Reserva]:
        return self.listar(where=lambda r: r.fecha >= desde, franja_id=franja_id, estado=EstadoReserva.ACTIVA)
