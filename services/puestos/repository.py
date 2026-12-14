from __future__ import annotations

from core.repository import Repository
from puestos.model import EstadoParte, Incidencia, ParteIncidente, Puesto


class PuestoRepository(Repository[Puesto]):
    COLECCION = "puestos"
    MODELO = Puesto

    def por_codigo(self, codigo: str) -> Puesto | None:
        codigo = codigo.strip().upper()
        return next(iter(self.listar(where=lambda p: p.codigo.upper() == codigo)), None)

    def activos(self) -> list[Puesto]:
        return sorted(self.listar(activo=True), key=lambda p: (p.fila, p.columna, p.codigo))


class IncidenciaRepository(Repository[Incidencia]):
    COLECCION = "incidencias"
    MODELO = Incidencia


class ParteRepository(Repository[ParteIncidente]):
    COLECCION = "partes_incidente"
    MODELO = ParteIncidente

    def abiertos_que_inhabilitan(self, puesto_id: str) -> list[ParteIncidente]:
        return self.listar(
            where=lambda p: p.abierto and p.puesto_inhabilitado,
            puesto_id=puesto_id,
        )

    def abiertos(self) -> list[ParteIncidente]:
        return self.listar(where=lambda p: p.estado != EstadoParte.CERRADO)
