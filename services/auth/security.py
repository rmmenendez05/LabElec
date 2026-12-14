from __future__ import annotations
import logging
import os
import secrets
import uuid
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt

from auth.errors import TokenInvalido
from auth.model import User
from auth.permisos import PoliticaAcceso
from auth.schemas import TokenPayload

log = logging.getLogger(__name__)


class PasswordHasher:
    """Hash de contraseñas con bcrypt. Solo se guarda el hash, nunca la contraseña."""

    def __init__(self, rondas: int | None = None):
        # 12 es el valor recomendado; los tests usan menos (BCRYPT_ROUNDS=4) para ir rápido.
        self.rondas = rondas or int(os.getenv("BCRYPT_ROUNDS", "12"))

    def hash(self, password: str) -> str:
        return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt(self.rondas)).decode("ascii")

    def verificar(self, password: str, password_hash: str) -> bool:
        try:
            return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("ascii"))
        except ValueError:
            # Hash corrupto o contraseña de más de 72 bytes: nunca coincide.
            return False


class TokenService:
    """Emite y valida JWT firmados con HS256 y una clave propia (``JWT_SECRET``)."""

    algoritmo = "HS256"

    def __init__(self, secret_key: str | None = None, expira_min: int | None = None):
        secret_key = secret_key or os.getenv("JWT_SECRET")
        if not secret_key:
            # Solo para desarrollo: con una clave aleatoria los tokens dejan
            # de valer cada vez que se reinicia el servidor.
            log.warning("JWT_SECRET no está definida: se usa una clave aleatoria temporal")
            secret_key = secrets.token_urlsafe(64)
        self._secret_key = secret_key
        self.expira_min = expira_min or int(os.getenv("JWT_EXPIRA_MIN", "60"))

    @property
    def expires_in(self) -> int:
        """Duración del token en segundos (campo ``expires_in`` de la respuesta)."""
        return self.expira_min * 60

    def crear_token(self, u: User) -> str:
        ahora = datetime.now(timezone.utc)
        payload = {
            "sub": str(u.id),
            "rol": u.rol.value,
            "scopes": sorted(p.value for p in PoliticaAcceso.permisos(u.rol)),
            "iat": int(ahora.timestamp()),
            "exp": int((ahora + timedelta(minutes=self.expira_min)).timestamp()),
            "jti": uuid.uuid4().hex,
        }
        return jwt.encode(payload, self._secret_key, algorithm=self.algoritmo)

    def decodificar(self, token: str) -> TokenPayload:
        """Valida firma y caducidad. Lanza ``TokenInvalido`` si algo falla."""
        try:
            datos = jwt.decode(
                token,
                self._secret_key,
                algorithms=[self.algoritmo],
                options={"require": ["sub", "exp", "iat", "jti"]},
            )
            return TokenPayload.model_validate(datos)
        except jwt.ExpiredSignatureError as e:
            raise TokenInvalido("El token ha caducado") from e
        except Exception as e:  # firma, formato o payload incorrectos
            raise TokenInvalido() from e
