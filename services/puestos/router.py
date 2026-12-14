from datetime import date, time
from typing import Annotated

from fastapi import APIRouter, Depends, Response, status

from core.database import db
from auth.dependencies import require_permiso
from auth.model import User
from auth.permisos import Permiso
from puestos.model import EstadoIncidencia, EstadoParte, EstadoPuesto, Incidencia, ParteIncidente, Puesto
from puestos.schemas import (
    CambioEstadoRequest,
    CerrarParteRequest,
    IncidenciaCreate,
    ParteCreate,
    ParteUpdate,
    PuestoCreate,
    PuestoEnMapa,
    PuestoUpdate,
)
from puestos.service import IncidenciaService, ParteService, PuestoService


def get_puesto_service() -> PuestoService:
    return PuestoService.desde_db(db)


def get_incidencia_service() -> IncidenciaService:
    return IncidenciaService.desde_db(db)


def get_parte_service() -> ParteService:
    return ParteService.desde_db(db)


PuestosDep = Annotated[PuestoService, Depends(get_puesto_service)]
IncidenciasDep = Annotated[IncidenciaService, Depends(get_incidencia_service)]
PartesDep = Annotated[ParteService, Depends(get_parte_service)]


def _con(p: Permiso):
    return Annotated[User, Depends(require_permiso(p))]


Lector = _con(Permiso.PUESTOS_VER)
Gestor = _con(Permiso.PUESTOS_GESTIONAR)
Notificador = _con(Permiso.INCIDENCIAS_NOTIFICAR)
AbrePartes = _con(Permiso.PARTES_ABRIR)
GestorPartes = _con(Permiso.PARTES_GESTIONAR)

router = APIRouter(prefix="/puestos", tags=["puestos (R4)"])


# ---------------------------------------------------------------------- #
# Incidencias y partes (rutas fijas antes que /{puesto_id})
# ---------------------------------------------------------------------- #
@router.post("/incidencias", response_model=Incidencia, status_code=status.HTTP_201_CREATED)
def notificar_incidencia(req: IncidenciaCreate, actor: Notificador, service: IncidenciasDep):
    return service.notificar(req, actor)


@router.get("/incidencias", response_model=list[Incidencia])
def listar_incidencias(actor: Notificador, service: IncidenciasDep,
                       estado: EstadoIncidencia | None = None, puesto_id: str | None = None):
    """Administradores y profesores ven todas; los alumnos, las suyas."""
    return service.listar(actor, estado, puesto_id)


@router.get("/incidencias/{incidencia_id}", response_model=Incidencia)
def ver_incidencia(incidencia_id: str, actor: Notificador, service: IncidenciasDep):
    return service.obtener(incidencia_id, actor)


@router.post("/incidencias/{incidencia_id}/descartar", response_model=Incidencia)
def descartar_incidencia(incidencia_id: str, _: GestorPartes, service: IncidenciasDep):
    return service.descartar(incidencia_id)


@router.post("/partes", response_model=ParteIncidente, status_code=status.HTTP_201_CREATED)
def abrir_parte(req: ParteCreate, actor: AbrePartes, service: PartesDep):
    return service.abrir(req, actor)


@router.get("/partes", response_model=list[ParteIncidente])
def listar_partes(_: AbrePartes, service: PartesDep, estado: EstadoParte | None = None, puesto_id: str | None = None):
    return service.listar(estado, puesto_id)


@router.get("/partes/{parte_id}", response_model=ParteIncidente)
def ver_parte(parte_id: str, _: AbrePartes, service: PartesDep):
    return service.obtener(parte_id)


@router.patch("/partes/{parte_id}", response_model=ParteIncidente)
def gestionar_parte(parte_id: str, req: ParteUpdate, _: GestorPartes, service: PartesDep):
    return service.actualizar(parte_id, req)


@router.post("/partes/{parte_id}/cierre", response_model=ParteIncidente)
def cerrar_parte(parte_id: str, req: CerrarParteRequest, _: GestorPartes, service: PartesDep):
    return service.cerrar(parte_id, req)


# ---------------------------------------------------------------------- #
# Puestos
# ---------------------------------------------------------------------- #
@router.get("", response_model=list[Puesto])
def listar_puestos(_: Lector, service: PuestosDep, estado: EstadoPuesto | None = None, incluir_bajas: bool = False):
    return service.listar(estado, incluir_bajas)


@router.get("/mapa", response_model=list[PuestoEnMapa])
def mapa(_: Lector, service: PuestosDep, fecha: date | None = None, hora: time | None = None):
    """Estado real de cada puesto en ese momento (por defecto, ahora)."""
    return service.mapa(fecha, hora)


@router.post("", response_model=Puesto, status_code=status.HTTP_201_CREATED)
def crear_puesto(req: PuestoCreate, _: Gestor, service: PuestosDep):
    return service.crear(req)


@router.get("/{puesto_id}", response_model=Puesto)
def ver_puesto(puesto_id: str, _: Lector, service: PuestosDep):
    return service.obtener(puesto_id)


@router.patch("/{puesto_id}", response_model=Puesto)
def editar_puesto(puesto_id: str, req: PuestoUpdate, _: Gestor, service: PuestosDep):
    return service.actualizar(puesto_id, req)


@router.delete("/{puesto_id}", status_code=status.HTTP_204_NO_CONTENT)
def baja_puesto(puesto_id: str, _: Gestor, service: PuestosDep):
    """Baja lógica: deja de salir en la lista y en el mapa."""
    service.dar_de_baja(puesto_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.patch("/{puesto_id}/estado", response_model=Puesto)
def cambiar_estado(puesto_id: str, req: CambioEstadoRequest, _: Gestor, service: PuestosDep):
    return service.cambiar_estado(puesto_id, req.estado)
