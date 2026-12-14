from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, Response, status

from core.database import db
from core.horario import DiaSemana
from auth.dependencies import require_alguno, require_permiso
from auth.model import User
from auth.permisos import Permiso
from acceso_libre.model import EstadoReserva, FranjaLibre, Reserva
from acceso_libre.schemas import AsignarPuestoRequest, Disponibilidad, FranjaCreate, FranjaUpdate, ReservaCreate
from acceso_libre.service import FranjaService, ReservaService


def get_franja_service() -> FranjaService:
    return FranjaService.desde_db(db)


def get_reserva_service() -> ReservaService:
    return ReservaService.desde_db(db)


FranjasDep = Annotated[FranjaService, Depends(get_franja_service)]
ReservasDep = Annotated[ReservaService, Depends(get_reserva_service)]
Lector = Annotated[User, Depends(require_permiso(Permiso.ACCESO_LIBRE_VER))]
Configurador = Annotated[User, Depends(require_permiso(Permiso.ACCESO_LIBRE_CONFIGURAR))]
Alumno = Annotated[User, Depends(require_permiso(Permiso.RESERVAS_CREAR_PROPIAS))]
UsuarioReservas = Annotated[User, Depends(require_alguno(Permiso.RESERVAS_CREAR_PROPIAS, Permiso.RESERVAS_GESTIONAR_TODAS))]
GestorReservas = Annotated[User, Depends(require_permiso(Permiso.RESERVAS_GESTIONAR_TODAS))]

router = APIRouter(prefix="/acceso-libre", tags=["acceso libre (R2)"])


# ---------------------------------------------------------------------- #
# Franjas
# ---------------------------------------------------------------------- #
@router.get("/franjas", response_model=list[FranjaLibre])
def listar_franjas(_: Lector, service: FranjasDep, dia: DiaSemana | None = None, incluir_inactivas: bool = False):
    return service.listar(dia, incluir_inactivas)


@router.post("/franjas", response_model=FranjaLibre, status_code=status.HTTP_201_CREATED)
def crear_franja(req: FranjaCreate, _: Configurador, service: FranjasDep):
    return service.crear(req)


@router.get("/franjas/{franja_id}", response_model=FranjaLibre)
def ver_franja(franja_id: str, _: Lector, service: FranjasDep):
    return service.obtener(franja_id)


@router.patch("/franjas/{franja_id}", response_model=FranjaLibre)
def editar_franja(franja_id: str, req: FranjaUpdate, _: Configurador, service: FranjasDep):
    return service.actualizar(franja_id, req)


@router.delete("/franjas/{franja_id}", status_code=status.HTTP_204_NO_CONTENT)
def eliminar_franja(franja_id: str, _: Configurador, service: FranjasDep):
    service.eliminar(franja_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/disponibilidad", response_model=list[Disponibilidad])
def disponibilidad(fecha: date, _: Lector, service: FranjasDep):
    """Franjas de ese día con las plazas ocupadas y libres y los puestos libres."""
    return service.disponibilidad(fecha)


# ---------------------------------------------------------------------- #
# Reservas
# ---------------------------------------------------------------------- #
@router.get("/reservas", response_model=list[Reserva])
def listar_reservas(
    actor: UsuarioReservas,
    service: ReservasDep,
    fecha: date | None = None,
    franja_id: str | None = None,
    estado: EstadoReserva | None = None,
):
    """El alumno ve las suyas; el administrador, todas."""
    return service.listar(actor, fecha, franja_id, estado)


@router.post("/reservas", response_model=Reserva, status_code=status.HTTP_201_CREATED)
def reservar(req: ReservaCreate, actor: Alumno, service: ReservasDep):
    return service.crear(req, actor)


@router.get("/reservas/{reserva_id}", response_model=Reserva)
def ver_reserva(reserva_id: str, actor: UsuarioReservas, service: ReservasDep):
    return service.obtener(reserva_id, actor)


@router.post("/reservas/{reserva_id}/cancelar", response_model=Reserva)
def cancelar_reserva(reserva_id: str, actor: UsuarioReservas, service: ReservasDep):
    return service.cancelar(reserva_id, actor)


@router.patch("/reservas/{reserva_id}/puesto", response_model=Reserva)
def asignar_puesto(reserva_id: str, req: AsignarPuestoRequest, _: GestorReservas, service: ReservasDep):
    return service.asignar_puesto(reserva_id, req.puesto_id)
