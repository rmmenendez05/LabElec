from typing import Annotated

from fastapi import APIRouter, Depends, Response, status

from core.database import db
from core.horario import DiaSemana
from auth.dependencies import require_alguno, require_permiso
from auth.model import User
from auth.permisos import Permiso
from turnos.model import Asignatura, Grupo
from turnos.schemas import (
    AsignarPuestosRequest,
    AsignaturaCreate,
    AsignaturaUpdate,
    CalendarioSemanal,
    GrupoCreate,
    GrupoUpdate,
    TurnoCreate,
    TurnoDetalle,
    TurnoUpdate,
)
from turnos.service import AsignaturaService, TurnoService


def get_asignatura_service() -> AsignaturaService:
    return AsignaturaService.desde_db(db)


def get_turno_service() -> TurnoService:
    return TurnoService.desde_db(db)


AsignaturasDep = Annotated[AsignaturaService, Depends(get_asignatura_service)]
TurnosDep = Annotated[TurnoService, Depends(get_turno_service)]
Lector = Annotated[User, Depends(require_permiso(Permiso.TURNOS_VER))]
AdminTurnos = Annotated[User, Depends(require_permiso(Permiso.TURNOS_GESTIONAR_TODOS))]
GestorTurnos = Annotated[User, Depends(require_alguno(Permiso.TURNOS_GESTIONAR_TODOS, Permiso.TURNOS_GESTIONAR_PROPIOS))]
AsignadorPuestos = Annotated[User, Depends(require_permiso(Permiso.PUESTOS_ASIGNAR))]

router = APIRouter(prefix="/turnos", tags=["turnos (R1)"])


# ---------------------------------------------------------------------- #
# Asignaturas  (rutas fijas antes que /{turno_id})
# ---------------------------------------------------------------------- #
@router.get("/asignaturas", response_model=list[Asignatura])
def listar_asignaturas(_: Lector, service: AsignaturasDep):
    return service.listar_asignaturas()


@router.post("/asignaturas", response_model=Asignatura, status_code=status.HTTP_201_CREATED)
def crear_asignatura(req: AsignaturaCreate, _: AdminTurnos, service: AsignaturasDep):
    return service.crear_asignatura(req)


@router.get("/asignaturas/{asignatura_id}", response_model=Asignatura)
def ver_asignatura(asignatura_id: str, _: Lector, service: AsignaturasDep):
    return service.obtener_asignatura(asignatura_id)


@router.patch("/asignaturas/{asignatura_id}", response_model=Asignatura)
def editar_asignatura(asignatura_id: str, req: AsignaturaUpdate, _: AdminTurnos, service: AsignaturasDep):
    return service.actualizar_asignatura(asignatura_id, req)


@router.delete("/asignaturas/{asignatura_id}", status_code=status.HTTP_204_NO_CONTENT)
def eliminar_asignatura(asignatura_id: str, _: AdminTurnos, service: AsignaturasDep):
    service.eliminar_asignatura(asignatura_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# ---------------------------------------------------------------------- #
# Grupos
# ---------------------------------------------------------------------- #
@router.get("/grupos", response_model=list[Grupo])
def listar_grupos(_: Lector, service: AsignaturasDep, asignatura_id: str | None = None):
    return service.listar_grupos(asignatura_id)


@router.post("/grupos", response_model=Grupo, status_code=status.HTTP_201_CREATED)
def crear_grupo(req: GrupoCreate, _: AdminTurnos, service: AsignaturasDep):
    return service.crear_grupo(req)


@router.get("/grupos/{grupo_id}", response_model=Grupo)
def ver_grupo(grupo_id: str, _: Lector, service: AsignaturasDep):
    return service.obtener_grupo(grupo_id)


@router.patch("/grupos/{grupo_id}", response_model=Grupo)
def editar_grupo(grupo_id: str, req: GrupoUpdate, _: AdminTurnos, service: AsignaturasDep):
    return service.actualizar_grupo(grupo_id, req)


@router.delete("/grupos/{grupo_id}", status_code=status.HTTP_204_NO_CONTENT)
def eliminar_grupo(grupo_id: str, _: AdminTurnos, service: AsignaturasDep):
    service.eliminar_grupo(grupo_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# ---------------------------------------------------------------------- #
# Turnos
# ---------------------------------------------------------------------- #
@router.get("", response_model=list[TurnoDetalle])
def listar_turnos(
    _: Lector,
    service: TurnosDep,
    dia: DiaSemana | None = None,
    profesor_id: str | None = None,
    grupo_id: str | None = None,
    asignatura_id: str | None = None,
):
    """Lista ordenada por día y hora de inicio."""
    return service.listar(dia, profesor_id, grupo_id, asignatura_id)


@router.get("/semana", response_model=CalendarioSemanal)
def calendario_semanal(_: Lector, service: TurnosDep, profesor_id: str | None = None, grupo_id: str | None = None):
    """Calendario semanal: un objeto con una lista de turnos por día (LUNES … VIERNES)."""
    return service.calendario(profesor_id, grupo_id)


@router.post("", response_model=TurnoDetalle, status_code=status.HTTP_201_CREATED)
def crear_turno(req: TurnoCreate, actor: GestorTurnos, service: TurnosDep):
    return service.crear(req, actor)


@router.get("/{turno_id}", response_model=TurnoDetalle)
def ver_turno(turno_id: str, _: Lector, service: TurnosDep):
    return service.obtener(turno_id)


@router.patch("/{turno_id}", response_model=TurnoDetalle)
def editar_turno(turno_id: str, req: TurnoUpdate, actor: GestorTurnos, service: TurnosDep):
    return service.actualizar(turno_id, req, actor)


@router.delete("/{turno_id}", status_code=status.HTTP_204_NO_CONTENT)
def eliminar_turno(turno_id: str, actor: GestorTurnos, service: TurnosDep):
    service.eliminar(turno_id, actor)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.put("/{turno_id}/puestos", response_model=TurnoDetalle)
def asignar_puestos(turno_id: str, req: AsignarPuestosRequest, actor: AsignadorPuestos, service: TurnosDep):
    return service.asignar_puestos(turno_id, req.puestos_ids, actor)
