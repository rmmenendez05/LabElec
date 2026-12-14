from __future__ import annotations

from core.repository import Repository
from inventario.model import EstadoPrestamo, Material, Prestamo, ReporteDefecto


class MaterialRepository(Repository[Material]):
    COLECCION = "materiales"
    MODELO = Material


class PrestamoRepository(Repository[Prestamo]):
    COLECCION = "prestamos"
    MODELO = Prestamo

    def activos_de_material(self, material_id: str) -> list[Prestamo]:
        return self.listar(material_id=material_id, estado=EstadoPrestamo.ACTIVO)


class ReporteRepository(Repository[ReporteDefecto]):
    COLECCION = "reportes_defecto"
    MODELO = ReporteDefecto
