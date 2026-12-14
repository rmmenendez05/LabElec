from __future__ import annotations

from core.horario import DiaSemana
from core.repository import Repository
from turnos.model import Asignatura, Grupo, Turno


class AsignaturaRepository(Repository[Asignatura]):
    COLECCION = "asignaturas"
    MODELO = Asignatura

    def por_codigo(self, codigo: str) -> Asignatura | None:
        codigo = codigo.strip().upper()
        return next(iter(self.listar(where=lambda a: a.codigo.upper() == codigo)), None)

    def que_necesitan(self, material_id: str) -> list[Asignatura]:
        return self.listar(where=lambda a: any(m.material_id == material_id for m in a.materiales_requeridos))


class GrupoRepository(Repository[Grupo]):
    COLECCION = "grupos"
    MODELO = Grupo


class TurnoRepository(Repository[Turno]):
    COLECCION = "turnos"
    MODELO = Turno

    def del_dia(self, dia: DiaSemana) -> list[Turno]:
        return self.listar(dia=dia)

    def con_puesto(self, puesto_id: str) -> list[Turno]:
        return self.listar(where=lambda t: puesto_id in t.puestos_ids)
