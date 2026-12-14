from typing import Annotated

from fastapi import APIRouter, Depends, Response, status

from core.database import db
from auth.dependencies import require_permiso
from auth.model import User
from auth.permisos import Permiso
from inventario.model import EstadoMaterial, EstadoPrestamo, EstadoReporte, Prestamo, ReporteDefecto
from inventario.schemas import (
    AvisoStock,
    CantidadRequest,
    DevolucionRequest,
    MaterialCreate,
    MaterialPublico,
    MaterialUpdate,
    NecesidadesAsignatura,
    NecesidadesRequest,
    PrestamoCreate,
    ReporteCreate,
    ResolverReporteRequest,
)
from inventario.service import MaterialService, PrestamoService, StockService


def get_material_service() -> MaterialService:
    return MaterialService.desde_db(db)


def get_prestamo_service() -> PrestamoService:
    return PrestamoService.desde_db(db)


def get_stock_service() -> StockService:
    return StockService.desde_db(db)


MaterialesDep = Annotated[MaterialService, Depends(get_material_service)]
PrestamosDep = Annotated[PrestamoService, Depends(get_prestamo_service)]
StockDep = Annotated[StockService, Depends(get_stock_service)]


def _con(p: Permiso):
    return Annotated[User, Depends(require_permiso(p))]


Lector = _con(Permiso.INVENTARIO_VER)
Gestor = _con(Permiso.INVENTARIO_GESTIONAR)
Marcador = _con(Permiso.MATERIAL_MARCAR_DEFECTUOSO)
Reportero = _con(Permiso.MATERIAL_REPORTAR_DEFECTUOSO)
Prestador = _con(Permiso.PRESTAMOS_REGISTRAR)
LectorPrestamos = _con(Permiso.PRESTAMOS_VER_PROPIOS)
LectorAvisos = _con(Permiso.STOCK_AVISOS_VER)
IndicadorMaterial = _con(Permiso.ASIGNATURA_MATERIAL_INDICAR)

router = APIRouter(prefix="/inventario", tags=["inventario (R3)"])


# ---------------------------------------------------------------------- #
# Material
# ---------------------------------------------------------------------- #
@router.get("/materiales", response_model=list[MaterialPublico])
def listar_materiales(
    _: Lector,
    service: MaterialesDep,
    q: str | None = None,
    categoria: str | None = None,
    ubicacion: str | None = None,
    estado: EstadoMaterial | None = None,
    incluir_bajas: bool = False,
):
    """Búsqueda (``q`` en nombre, categoría, ubicación y descripción) y filtros combinables."""
    return service.listar(q, categoria, ubicacion, estado, incluir_bajas)


@router.post("/materiales", response_model=MaterialPublico, status_code=status.HTTP_201_CREATED)
def crear_material(req: MaterialCreate, _: Gestor, service: MaterialesDep):
    return service.crear(req)


@router.get("/categorias", response_model=list[str])
def categorias(_: Lector, service: MaterialesDep):
    return service.categorias()


@router.get("/materiales/{material_id}", response_model=MaterialPublico)
def ver_material(material_id: str, _: Lector, service: MaterialesDep):
    return service.obtener(material_id)


@router.patch("/materiales/{material_id}", response_model=MaterialPublico)
def editar_material(material_id: str, req: MaterialUpdate, _: Gestor, service: MaterialesDep):
    return service.actualizar(material_id, req)


@router.delete("/materiales/{material_id}", status_code=status.HTTP_204_NO_CONTENT)
def baja_material(material_id: str, _: Gestor, service: MaterialesDep):
    """Baja lógica: deja de salir en los listados."""
    service.dar_de_baja(material_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# ---------------------------------------------------------------------- #
# Defectos
# ---------------------------------------------------------------------- #
@router.post("/materiales/{material_id}/defectuosos", response_model=MaterialPublico)
def marcar_defectuoso(material_id: str, req: CantidadRequest, _: Marcador, service: MaterialesDep):
    return service.marcar_defectuoso(material_id, req.cantidad)


@router.post("/materiales/{material_id}/reparaciones", response_model=MaterialPublico)
def reparar(material_id: str, req: CantidadRequest, _: Gestor, service: MaterialesDep):
    return service.reparar(material_id, req.cantidad)


@router.post("/materiales/{material_id}/reportes", response_model=ReporteDefecto,
             status_code=status.HTTP_201_CREATED)
def reportar_defecto(material_id: str, req: ReporteCreate, actor: Reportero, service: MaterialesDep):
    return service.reportar(material_id, req, actor)


@router.get("/reportes", response_model=list[ReporteDefecto])
def listar_reportes(_: Marcador, service: MaterialesDep, estado: EstadoReporte | None = None):
    return service.listar_reportes(estado)


@router.post("/reportes/{reporte_id}/resolver", response_model=ReporteDefecto)
def resolver_reporte(reporte_id: str, req: ResolverReporteRequest, actor: Gestor, service: MaterialesDep):
    return service.resolver_reporte(reporte_id, req.confirmar, actor)


# ---------------------------------------------------------------------- #
# Préstamos
# ---------------------------------------------------------------------- #
@router.get("/prestamos", response_model=list[Prestamo])
def listar_prestamos(
    actor: LectorPrestamos,
    service: PrestamosDep,
    estado: EstadoPrestamo | None = None,
    material_id: str | None = None,
    usuario_id: str | None = None,
):
    """El administrador ve todos; el resto, solo los suyos."""
    return service.listar(actor, estado, material_id, usuario_id)


@router.post("/prestamos", response_model=Prestamo, status_code=status.HTTP_201_CREATED)
def registrar_prestamo(req: PrestamoCreate, actor: Prestador, service: PrestamosDep):
    return service.registrar(req, actor)


@router.get("/prestamos/{prestamo_id}", response_model=Prestamo)
def ver_prestamo(prestamo_id: str, actor: LectorPrestamos, service: PrestamosDep):
    return service.obtener(prestamo_id, actor)


@router.post("/prestamos/{prestamo_id}/devolucion", response_model=Prestamo)
def registrar_devolucion(prestamo_id: str, req: DevolucionRequest, _: Prestador, service: PrestamosDep):
    return service.devolver(prestamo_id, req)


# ---------------------------------------------------------------------- #
# Stock y necesidades por asignatura
# ---------------------------------------------------------------------- #
@router.get("/avisos-stock", response_model=list[AvisoStock])
def avisos_stock(actor: LectorAvisos, service: StockDep):
    return service.avisos(actor)


@router.get("/asignaturas/{asignatura_id}/materiales", response_model=NecesidadesAsignatura)
def ver_necesidades(asignatura_id: str, _: Lector, service: StockDep):
    return service.necesidades(asignatura_id)


@router.put("/asignaturas/{asignatura_id}/materiales", response_model=NecesidadesAsignatura)
def fijar_necesidades(asignatura_id: str, req: NecesidadesRequest, actor: IndicadorMaterial, service: StockDep):
    return service.fijar_necesidades(asignatura_id, req.materiales, actor)
