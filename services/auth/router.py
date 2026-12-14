from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Response, status
from fastapi.security import OAuth2PasswordRequestForm

from auth.dependencies import (
    AuthServiceDep,
    CurrentUser,
    TokenDep,
    UsuarioServiceDep,
    require_roles,
)
from auth.model import Role
from auth.schemas import (
    ActualizarPerfilRequest,
    ActualizarUsuarioRequest,
    CambioPasswordRequest,
    CrearUsuarioRequest,
    EstadoRequest,
    RegistroAlumnoRequest,
    ResetPasswordResponse,
    TokenResponse,
    UsuarioPublico,
)

# ---------------------------------------------------------------------- #
# /services/v1/auth  (el prefijo de versión lo pone main.py)
# ---------------------------------------------------------------------- #
auth_router = APIRouter(prefix="/auth", tags=["auth"])


@auth_router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def registrar(req: RegistroAlumnoRequest, service: AuthServiceDep):
    """Registro de alumno. Devuelve un token: el alumno queda con la sesión iniciada."""
    return service.registrar_alumno(req)


@auth_router.post("/token", response_model=TokenResponse)
def login(form: Annotated[OAuth2PasswordRequestForm, Depends()], service: AuthServiceDep):
    """Login OAuth2 (password flow, formulario). ``username`` es el email."""
    return service.autenticar(form.username, form.password)


@auth_router.get("/me", response_model=UsuarioPublico)
def ver_perfil(usuario: CurrentUser):
    return usuario.to_publico()


@auth_router.patch("/me", response_model=UsuarioPublico)
def editar_perfil(req: ActualizarPerfilRequest, usuario: CurrentUser, service: AuthServiceDep):
    return service.actualizar_perfil(usuario, req)


@auth_router.patch("/me/password", status_code=status.HTTP_204_NO_CONTENT)
def cambiar_password(req: CambioPasswordRequest, usuario: CurrentUser, service: AuthServiceDep):
    service.cambiar_password(usuario, req)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@auth_router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(_: CurrentUser, token: TokenDep, service: AuthServiceDep):
    service.logout(token)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# ---------------------------------------------------------------------- #
# /services/v1/auth/users  (solo ADMIN)
# ---------------------------------------------------------------------- #
users_router = APIRouter(
    prefix="/auth/users",
    tags=["auth · usuarios"],
    dependencies=[Depends(require_roles(Role.ADMIN))],
)


@users_router.get("", response_model=list[UsuarioPublico])
def listar_usuarios(service: UsuarioServiceDep, rol: Role | None = None, activo: bool | None = None):
    return service.listar(rol=rol, activo=activo)


@users_router.post("", response_model=UsuarioPublico, status_code=status.HTTP_201_CREATED)
def crear_usuario(req: CrearUsuarioRequest, service: UsuarioServiceDep):
    return service.crear(req)


@users_router.get("/{usuario_id}", response_model=UsuarioPublico)
def ver_usuario(usuario_id: UUID, service: UsuarioServiceDep):
    return service.obtener(usuario_id)


@users_router.patch("/{usuario_id}", response_model=UsuarioPublico)
def editar_usuario(usuario_id: UUID, req: ActualizarUsuarioRequest, service: UsuarioServiceDep):
    return service.actualizar(usuario_id, req)


@users_router.patch("/{usuario_id}/estado", response_model=UsuarioPublico)
def cambiar_estado(usuario_id: UUID, req: EstadoRequest, service: UsuarioServiceDep):
    return service.set_activo(usuario_id, req.activo)


@users_router.post("/{usuario_id}/reset-password", response_model=ResetPasswordResponse)
def reset_password(usuario_id: UUID, service: UsuarioServiceDep):
    return ResetPasswordResponse(password_temporal=service.reset_password(usuario_id))
