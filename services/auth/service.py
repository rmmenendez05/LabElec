from __future__ import annotations
import secrets
import uuid
from datetime import datetime, timezone
from typing import Any
from uuid import UUID

from pydantic import ValidationError

from auth.errors import (
    CredencialesInvalidas,
    CuentaDesactivada,
    DatosInvalidos,
    OperacionNoPermitida,
    PasswordIncorrecta,
    TokenInvalido,
    UsuarioNoEncontrado,
)
from auth.model import AdminType, Alumno, Role, User
from auth.repository import TokenRevocadoRepository, UsuarioRepository
from auth.schemas import (
    ActualizarPerfilRequest,
    ActualizarUsuarioRequest,
    CambioPasswordRequest,
    CrearUsuarioRequest,
    RegistroAlumnoRequest,
    TokenResponse,
    UsuarioPublico,
)
from auth.security import PasswordHasher, TokenService


def _ahora() -> datetime:
    return datetime.now(timezone.utc)


def _errores(e: ValidationError) -> str:
    """Resume un ValidationError de Pydantic en un texto legible."""
    return "; ".join(
        f"{'.'.join(str(p) for p in err['loc']) or 'datos'}: {err['msg']}" for err in e.errors()
    )


class AuthService:
    """Registro, login y gestión de la propia cuenta (rutas ``/auth``)."""

    def __init__(
        self,
        repo: UsuarioRepository,
        hasher: PasswordHasher,
        tokens: TokenService,
        revocados: TokenRevocadoRepository,
    ):
        self.repo = repo
        self.hasher = hasher
        self.tokens = tokens
        self.revocados = revocados

    # ------------------------------------------------------------------ #
    # Registro y login
    # ------------------------------------------------------------------ #
    def registrar_alumno(self, req: RegistroAlumnoRequest) -> TokenResponse:
        """Alta de alumno desde la app. El rol se fuerza a ALUMNO e inicia sesión."""
        alumno = Alumno(
            id=uuid.uuid4(),
            email=req.email,
            nombre=req.nombre,
            apellidos=req.apellidos,
            password_hash=self.hasher.hash(req.password),
            creado_en=_ahora(),
            grupo_id=req.grupo_id,
            curso=req.curso,
        )
        creado = self.repo.crear(alumno)  # EmailYaRegistrado -> 409
        return self._emitir_token(creado)

    def autenticar(self, email: str, password: str) -> TokenResponse:
        """Login OAuth2 (password flow). ``email`` es el ``username`` del formulario."""
        usuario = self.repo.por_email(email)
        # Misma respuesta si el email no existe o la contraseña falla,
        # para no revelar qué emails están registrados.
        if usuario is None or not self.hasher.verificar(password, usuario.password_hash):
            raise CredencialesInvalidas()
        if not usuario.activo:
            raise CuentaDesactivada()
        usuario = self.repo.actualizar(usuario.id, {"ultimo_acceso": _ahora()}) or usuario
        return self._emitir_token(usuario)

    def usuario_desde_token(self, token: str) -> User:
        """
        Valida el JWT y relee el usuario de la base de datos en cada petición,
        así un usuario desactivado o con otro rol pierde el acceso al momento.
        """
        payload = self.tokens.decodificar(token)
        if self.revocados.esta_revocado(payload.jti):
            raise TokenInvalido("La sesión se ha cerrado")
        usuario = self.repo.por_id(payload.sub)
        if usuario is None:
            raise TokenInvalido()
        if not usuario.activo:
            raise CuentaDesactivada()
        return usuario

    def logout(self, token: str) -> None:
        """Revoca el token actual (su ``jti``) hasta que caduque."""
        payload = self.tokens.decodificar(token)
        self.revocados.revocar(payload.jti, payload.exp)

    # ------------------------------------------------------------------ #
    # Cuenta propia
    # ------------------------------------------------------------------ #
    def actualizar_perfil(self, u: User, req: ActualizarPerfilRequest) -> UsuarioPublico:
        cambios = req.model_dump(exclude_none=True)
        if not cambios:
            return u.to_publico()
        actualizado = self.repo.actualizar(u.id, cambios)
        if actualizado is None:
            raise UsuarioNoEncontrado()
        return actualizado.to_publico()

    def cambiar_password(self, u: User, req: CambioPasswordRequest) -> None:
        if not self.hasher.verificar(req.password_actual, u.password_hash):
            raise PasswordIncorrecta()
        if req.password_actual == req.password_nueva:
            raise OperacionNoPermitida("La contraseña nueva debe ser distinta de la actual")
        self.repo.actualizar(u.id, {"password_hash": self.hasher.hash(req.password_nueva)})

    # ------------------------------------------------------------------ #
    def _emitir_token(self, u: User) -> TokenResponse:
        return TokenResponse(
            access_token=self.tokens.crear_token(u),
            expires_in=self.tokens.expires_in,
            usuario=u.to_publico(),
        )


class UsuarioService:
    """Gestión de usuarios por parte del administrador (rutas ``/users``)."""

    def __init__(self, repo: UsuarioRepository, hasher: PasswordHasher):
        self.repo = repo
        self.hasher = hasher

    def crear(self, req: CrearUsuarioRequest) -> UsuarioPublico:
        datos: dict[str, Any] = {
            **req.datos_rol,
            "id": uuid.uuid4(),
            "email": req.email,
            "nombre": req.nombre,
            "apellidos": req.apellidos,
            "rol": req.rol,
            "password_hash": self.hasher.hash(req.password_temporal),
            "activo": True,
            "creado_en": _ahora(),
            "ultimo_acceso": None,
        }
        try:
            usuario = self.repo._a_modelo(datos)
        except ValidationError as e:
            raise DatosInvalidos(_errores(e)) from e
        return self.repo.crear(usuario).to_publico()

    def listar(self, rol: Role | None = None, activo: bool | None = None) -> list[UsuarioPublico]:
        return [u.to_publico() for u in self.repo.listar(rol=rol, activo=activo)]

    def obtener(self, usuario_id: UUID | str) -> UsuarioPublico:
        return self._obtener(usuario_id).to_publico()

    def actualizar(self, usuario_id: UUID | str, req: ActualizarUsuarioRequest) -> UsuarioPublico:
        """Edita datos básicos y, si viene ``rol``, cambia el rol con sus ``datos_rol``."""
        cambios = req.model_dump(exclude_none=True, exclude={"rol", "datos_rol"})
        if req.rol is not None:
            return self.cambiar_rol(usuario_id, req.rol, {**req.datos_rol, **cambios})
        return self._guardar(usuario_id, {**req.datos_rol, **cambios})

    def cambiar_rol(
        self, usuario_id: UUID | str, rol: Role, datos_rol: dict[str, Any] | None = None
    ) -> UsuarioPublico:
        actual = self._obtener(usuario_id)
        if actual.rol == Role.ADMIN and rol != Role.ADMIN:
            self._comprobar_quedan_admins(actual)
        return self._guardar(usuario_id, {**(datos_rol or {}), "rol": rol})

    def set_activo(self, usuario_id: UUID | str, activo: bool) -> UsuarioPublico:
        actual = self._obtener(usuario_id)
        if not activo and actual.rol == Role.ADMIN:
            self._comprobar_quedan_admins(actual)
        return self._guardar(usuario_id, {"activo": activo})

    def reset_password(self, usuario_id: UUID | str) -> str:
        """Genera, guarda y devuelve una contraseña temporal (solo se muestra una vez)."""
        self._obtener(usuario_id)
        temporal = secrets.token_urlsafe(9)  # 12 caracteres
        self.repo.actualizar(usuario_id, {"password_hash": self.hasher.hash(temporal)})
        return temporal

    def asegurar_admin_inicial(self, email: str, password: str) -> bool:
        """
        Crea el primer administrador si todavía no hay ninguno activo.
        Devuelve True si lo ha creado.
        """
        if self.repo.listar(rol=Role.ADMIN, activo=True):
            return False
        self.crear(CrearUsuarioRequest(
            email=email,
            password_temporal=password,
            nombre="Administrador",
            apellidos="LabElec",
            rol=Role.ADMIN,
            datos_rol={"tipo": AdminType.RESPONSABLE},
        ))
        return True

    # ------------------------------------------------------------------ #
    def _obtener(self, usuario_id: UUID | str) -> User:
        usuario = self.repo.por_id(usuario_id)
        if usuario is None:
            raise UsuarioNoEncontrado()
        return usuario

    def _guardar(self, usuario_id: UUID | str, cambios: dict[str, Any]) -> UsuarioPublico:
        try:
            actualizado = self.repo.actualizar(usuario_id, cambios)
        except ValidationError as e:
            raise DatosInvalidos(_errores(e)) from e
        if actualizado is None:
            raise UsuarioNoEncontrado()
        return actualizado.to_publico()

    def _comprobar_quedan_admins(self, saliente: User) -> None:
        """Impide quedarse sin ningún administrador activo."""
        otros = [a for a in self.repo.listar(rol=Role.ADMIN, activo=True) if a.id != saliente.id]
        if not otros:
            raise OperacionNoPermitida("Debe quedar al menos un administrador activo")
