"""Dependencias de FastAPI: servicios, usuario actual y control de acceso por rol/permiso."""
from functools import lru_cache
from typing import Annotated, Callable

from fastapi import Depends
from fastapi.security import OAuth2PasswordBearer

from core.constants import API_PREFIX
from core.database import db
from auth.errors import PermisoDenegado
from auth.model import Role, User
from auth.permisos import Permiso, PoliticaAcceso
from auth.repository import TokenRevocadoRepository, UsuarioRepository
from auth.security import PasswordHasher, TokenService
from auth.service import AuthService, UsuarioService

oauth2_scheme = OAuth2PasswordBearer(tokenUrl=f"{API_PREFIX}/auth/token")


# ---------------------------------------------------------------------- #
# Servicios (una instancia por proceso; los tests los sustituyen con
# app.dependency_overrides o limpiando la caché).
# ---------------------------------------------------------------------- #
@lru_cache
def get_token_service() -> TokenService:
    return TokenService()


@lru_cache
def get_password_hasher() -> PasswordHasher:
    return PasswordHasher()


def get_usuario_repository() -> UsuarioRepository:
    return UsuarioRepository(db)


def get_auth_service(
    repo: Annotated[UsuarioRepository, Depends(get_usuario_repository)],
    hasher: Annotated[PasswordHasher, Depends(get_password_hasher)],
    tokens: Annotated[TokenService, Depends(get_token_service)],
) -> AuthService:
    return AuthService(repo, hasher, tokens, TokenRevocadoRepository(repo.db))


def get_usuario_service(
    repo: Annotated[UsuarioRepository, Depends(get_usuario_repository)],
    hasher: Annotated[PasswordHasher, Depends(get_password_hasher)],
) -> UsuarioService:
    return UsuarioService(repo, hasher)


AuthServiceDep = Annotated[AuthService, Depends(get_auth_service)]
UsuarioServiceDep = Annotated[UsuarioService, Depends(get_usuario_service)]
TokenDep = Annotated[str, Depends(oauth2_scheme)]


# ---------------------------------------------------------------------- #
# Usuario actual y control de acceso
# ---------------------------------------------------------------------- #
def get_current_user(token: TokenDep, service: AuthServiceDep) -> User:
    """401 si el token no vale; 403 si la cuenta está desactivada."""
    return service.usuario_desde_token(token)


CurrentUser = Annotated[User, Depends(get_current_user)]


def require_roles(*roles: Role) -> Callable[[User], User]:
    """``Depends(require_roles(Role.ADMIN))``: 403 si el rol no está en la lista."""

    def dependencia(usuario: CurrentUser) -> User:
        if usuario.rol not in roles:
            raise PermisoDenegado()
        return usuario

    return dependencia


def require_permiso(p: Permiso) -> Callable[[User], User]:
    """``Depends(require_permiso(Permiso.TURNOS_VER))``: 403 si el rol no tiene el permiso."""

    def dependencia(usuario: CurrentUser) -> User:
        if not PoliticaAcceso.tiene_permiso(usuario.rol, p):
            raise PermisoDenegado()
        return usuario

    return dependencia


def require_alguno(*permisos: Permiso) -> Callable[[User], User]:
    """403 si el rol no tiene ninguno de los permisos (p. ej. «propias» o «todas»)."""

    def dependencia(usuario: CurrentUser) -> User:
        if not any(PoliticaAcceso.tiene_permiso(usuario.rol, p) for p in permisos):
            raise PermisoDenegado()
        return usuario

    return dependencia


def con_permiso(p: Permiso) -> type[User]:
    """Atajo para el parámetro del endpoint: ``actor: con_permiso(Permiso.X)``."""
    return Annotated[User, Depends(require_permiso(p))]  # type: ignore[return-value]
