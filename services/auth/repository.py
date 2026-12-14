from __future__ import annotations
from datetime import datetime, timezone
from typing import Any
from uuid import UUID

from core.database import JsonDatabase
from auth.errors import EmailYaRegistrado
from auth.model import Administrador, Alumno, Profesor, Role, User


class UsuarioRepository:
    """
    Acceso a los usuarios guardados en la colección ``auth``.

    Guarda los usuarios como dicts serializados a JSON y los devuelve como
    ``Administrador``, ``Profesor`` o ``Alumno`` según su ``rol``.
    No tiene borrado: las cuentas se desactivan con ``activo = False``.
    """

    COLECCION = "auth"
    _MODELOS: dict[Role, type[User]] = {
        Role.ADMIN: Administrador,
        Role.PROFESOR: Profesor,
        Role.ALUMNO: Alumno,
    }

    def __init__(self, db: JsonDatabase):
        self.db = db

    # ------------------------------------------------------------------ #
    # CREATE
    # ------------------------------------------------------------------ #
    def crear(self, usuario: User) -> User:
        """Guarda un usuario nuevo. Lanza ``EmailYaRegistrado`` si el email ya existe."""
        datos = self._a_documento(usuario)
        # Comprobar y crear dentro del mismo lock para que dos registros
        # simultáneos con el mismo email no pasen los dos (el RLock es reentrante).
        with self.db._lock:
            if self.por_email(datos["email"]) is not None:
                raise EmailYaRegistrado(f"El email '{datos['email']}' ya está registrado")
            return self._a_modelo(self.db.create(self.COLECCION, datos))

    # ------------------------------------------------------------------ #
    # READ
    # ------------------------------------------------------------------ #
    def por_id(self, usuario_id: UUID | str) -> User | None:
        doc = self.db.get_by_id(self.COLECCION, str(usuario_id))
        return self._a_modelo(doc) if doc else None

    def por_email(self, email: str) -> User | None:
        """Búsqueda sin distinguir mayúsculas."""
        docs = self.db.find(self.COLECCION, email=self._normalizar_email(email))
        return self._a_modelo(docs[0]) if docs else None

    def listar(self, **filtros: Any) -> list[User]:
        """
        Filtra por igualdad de campos, por ejemplo ``listar(rol=Role.PROFESOR, activo=True)``.
        Los filtros con valor ``None`` se ignoran, para pasar directamente los query params.
        """
        filtros = {k: v for k, v in filtros.items() if v is not None}
        return [self._a_modelo(doc) for doc in self.db.find(self.COLECCION, **filtros)]

    # ------------------------------------------------------------------ #
    # UPDATE
    # ------------------------------------------------------------------ #
    def actualizar(self, usuario_id: UUID | str, datos: dict[str, Any]) -> User | None:
        """
        Actualización parcial. Valida el resultado con el modelo del rol final,
        así que también sirve para cambiar el rol (lanza ``ValidationError`` si
        faltan los campos del rol nuevo). Devuelve ``None`` si no existe.
        Lanza ``EmailYaRegistrado`` si el nuevo email es de otro usuario.
        """
        with self.db._lock:
            actual = self.por_id(usuario_id)
            if actual is None:
                return None

            cambios = {k: v for k, v in datos.items() if k != "id"}
            nuevo = self._a_modelo({**actual.model_dump(), **cambios})
            documento = self._a_documento(nuevo)

            if documento["email"] != actual.email:
                otro = self.por_email(documento["email"])
                if otro is not None and otro.id != actual.id:
                    raise EmailYaRegistrado(f"El email '{documento['email']}' ya está registrado")

            guardado = self.db.update(self.COLECCION, str(usuario_id), documento)
            return self._a_modelo(guardado) if guardado else None

    # ------------------------------------------------------------------ #
    # Conversión
    # ------------------------------------------------------------------ #
    def _a_modelo(self, doc: dict[str, Any]) -> User:
        """Construye la subclase que corresponde al ``rol`` del documento."""
        modelo = self._MODELOS.get(doc.get("rol"), User)  # type: ignore[arg-type]
        return modelo.model_validate(doc)

    def _a_documento(self, usuario: User) -> dict[str, Any]:
        """Serializa a tipos JSON (UUID y datetime como texto) con el email normalizado."""
        doc = usuario.model_dump(mode="json")
        doc["email"] = self._normalizar_email(doc["email"])
        return doc

    @staticmethod
    def _normalizar_email(email: str) -> str:
        return email.strip().lower()


class TokenRevocadoRepository:
    """
    Lista negra de tokens (colección ``tokens_revocados``) para el logout.
    Guarda el ``jti`` y su ``exp``; pasado el ``exp`` el registro ya no hace falta
    y se purga al revocar otro token.
    """

    COLECCION = "tokens_revocados"

    def __init__(self, db: JsonDatabase):
        self.db = db

    def revocar(self, jti: str, exp: int) -> None:
        with self.db._lock:
            self._purgar_caducados()
            if self.db.get_by_id(self.COLECCION, jti) is None:
                self.db.create(self.COLECCION, {"id": jti, "exp": exp})

    def esta_revocado(self, jti: str) -> bool:
        return self.db.get_by_id(self.COLECCION, jti) is not None

    def _purgar_caducados(self) -> None:
        ahora = int(datetime.now(timezone.utc).timestamp())
        for doc in self.db.find(self.COLECCION, where=lambda d: d.get("exp", 0) < ahora):
            self.db.delete(self.COLECCION, doc["id"])
