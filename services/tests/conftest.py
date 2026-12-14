"""
Fixtures comunes.

Cada test usa una carpeta de datos vacía (``tmp_path``): la instancia global ``db``
se redirige a ella, así que los tests no tocan ``services/data`` ni se afectan entre sí.
"""
from __future__ import annotations
import os
import sys
import uuid
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any

# Configuración antes de importar la app.
os.environ.setdefault("JWT_SECRET", "secreto-de-tests-con-al-menos-32-bytes-de-largo")
os.environ.setdefault("BCRYPT_ROUNDS", "4")
os.environ.pop("ADMIN_EMAIL", None)
os.environ.pop("ADMIN_PASSWORD", None)
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # carpeta services/

import pytest
from fastapi.testclient import TestClient

from core.constants import ACTIVE_SERVICES, API_PREFIX
from core.database import db
from core.horario import DiaSemana
from auth.model import AdminType, Administrador, Alumno, Profesor, User
from auth.repository import UsuarioRepository
from auth.security import PasswordHasher

PASSWORD = "Secreta123"


def url(ruta: str) -> str:
    """``url("/turnos")`` → ``/services/v1/turnos``."""
    return f"{API_PREFIX}{ruta}"


def proxima_fecha(dia: DiaSemana, semanas: int = 1) -> date:
    """Fecha futura (al menos mañana) que cae en ``dia``."""
    hoy = date.today()
    delta = (dia.orden - hoy.weekday()) % 7 or 7
    return hoy + timedelta(days=delta + 7 * (semanas - 1))


@pytest.fixture(autouse=True)
def db_temporal(tmp_path: Path):
    """Redirige la base de datos global a una carpeta temporal vacía."""
    original = db.data_dir
    db.data_dir = tmp_path
    for coleccion in ACTIVE_SERVICES:
        db.init_collection(coleccion)
    yield tmp_path
    db.data_dir = original


@pytest.fixture
def client():
    from main import app
    with TestClient(app) as c:
        yield c


@dataclass
class Cuenta:
    usuario: User
    headers: dict[str, str]

    @property
    def id(self) -> str:
        return str(self.usuario.id)


@pytest.fixture
def crear_usuario():
    """Crea un usuario directamente en la base de datos y lo devuelve."""
    repo = UsuarioRepository(db)
    hasher = PasswordHasher()

    def _crear(rol: str = "ALUMNO", email: str | None = None, activo: bool = True, **extra: Any) -> User:
        base = dict(
            id=uuid.uuid4(),
            email=email or f"{rol.lower()}-{uuid.uuid4().hex[:6]}@labelec.es",
            nombre=extra.pop("nombre", rol.capitalize()),
            apellidos=extra.pop("apellidos", "Prueba"),
            password_hash=hasher.hash(extra.pop("password", PASSWORD)),
            activo=activo,
            creado_en=datetime.now(timezone.utc),
        )
        if rol == "ADMIN":
            usuario: User = Administrador(**base, tipo=extra.pop("tipo", AdminType.RESPONSABLE), **extra)
        elif rol == "PROFESOR":
            usuario = Profesor(**base, **extra)
        else:
            usuario = Alumno(**base, grupo_id=extra.pop("grupo_id", "g1"), **extra)
        return repo.crear(usuario)

    return _crear


def login(client: TestClient, email: str, password: str = PASSWORD) -> dict[str, str]:
    r = client.post(url("/auth/token"), data={"username": email, "password": password})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


@pytest.fixture
def cuenta(client, crear_usuario):
    """``cuenta("PROFESOR", asignaturas_ids=[...])`` → usuario + cabeceras con su token."""

    def _cuenta(rol: str, **extra: Any) -> Cuenta:
        usuario = crear_usuario(rol, **extra)
        return Cuenta(usuario, login(client, usuario.email))

    return _cuenta


@pytest.fixture
def admin(cuenta) -> Cuenta:
    return cuenta("ADMIN")


@pytest.fixture
def alumno(cuenta) -> Cuenta:
    return cuenta("ALUMNO")
