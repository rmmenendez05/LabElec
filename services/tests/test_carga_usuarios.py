"""Carga de usuarios: del JSON a los modelos, y del arranque al primer administrador."""
import json
import uuid

import pytest
from pydantic import ValidationError

from conftest import PASSWORD, login, url
from core.database import db
from auth.model import Administrador, Alumno, Profesor, Role, User
from auth.repository import UsuarioRepository
from auth.security import PasswordHasher


def _doc(rol: str, email: str, **extra) -> dict:
    return {
        "id": str(uuid.uuid4()),
        "email": email,
        "nombre": "Nombre",
        "apellidos": "Apellidos",
        "password_hash": PasswordHasher().hash(PASSWORD),
        "rol": rol,
        "activo": True,
        "creado_en": "2026-12-14T10:00:00+00:00",
        "ultimo_acceso": None,
        **extra,
    }


@pytest.fixture
def auth_json(db_temporal):
    """Escribe a mano un auth.json con un usuario de cada rol, como si viniera de disco."""
    docs = [
        _doc("ADMIN", "admin@labelec.es", tipo="TECNICO"),
        _doc("PROFESOR", "prof@labelec.es", departamento="Electrónica", asignaturas_ids=["a1", "a2"]),
        _doc("ALUMNO", "alu@labelec.es", grupo_id="g1", curso="2º"),
    ]
    (db_temporal / "auth.json").write_text(json.dumps(docs, ensure_ascii=False), encoding="utf-8")
    return docs


class TestCargaDesdeJson:
    def test_cada_rol_se_carga_con_su_clase(self, auth_json):
        repo = UsuarioRepository(db)
        usuarios = {u.email: u for u in repo.listar()}
        assert isinstance(usuarios["admin@labelec.es"], Administrador)
        assert isinstance(usuarios["prof@labelec.es"], Profesor)
        assert isinstance(usuarios["alu@labelec.es"], Alumno)

    def test_campos_propios_del_rol(self, auth_json):
        repo = UsuarioRepository(db)
        prof = repo.por_email("prof@labelec.es")
        alu = repo.por_email("alu@labelec.es")
        admin = repo.por_email("admin@labelec.es")
        assert prof.asignaturas_ids == ["a1", "a2"] and prof.departamento == "Electrónica"
        assert prof.imparte("a1") and not prof.imparte("a3")
        assert alu.grupo_id == "g1" and alu.curso == "2º"
        assert admin.tipo == "TECNICO"

    def test_tipos_convertidos(self, auth_json):
        u = UsuarioRepository(db).por_email("admin@labelec.es")
        assert isinstance(u.id, uuid.UUID)
        assert u.creado_en.year == 2026 and u.creado_en.tzinfo is not None

    def test_busqueda_por_email_sin_mayusculas_ni_espacios(self, auth_json):
        assert UsuarioRepository(db).por_email("  PROF@Labelec.ES ").rol == Role.PROFESOR

    def test_por_id_acepta_uuid_y_texto(self, auth_json):
        repo = UsuarioRepository(db)
        doc_id = auth_json[2]["id"]
        assert repo.por_id(doc_id).email == "alu@labelec.es"
        assert repo.por_id(uuid.UUID(doc_id)).email == "alu@labelec.es"
        assert repo.por_id(str(uuid.uuid4())) is None

    def test_filtros_de_listado(self, auth_json):
        repo = UsuarioRepository(db)
        repo.actualizar(auth_json[2]["id"], {"activo": False})
        assert [u.email for u in repo.listar(rol=Role.PROFESOR)] == ["prof@labelec.es"]
        assert len(repo.listar(activo=True)) == 2
        assert len(repo.listar(rol=None, activo=None)) == 3  # None = sin filtro

    def test_documento_invalido_falla_al_cargar(self, db_temporal):
        malo = _doc("ALUMNO", "sin-grupo@labelec.es")  # falta grupo_id, obligatorio para ALUMNO
        (db_temporal / "auth.json").write_text(json.dumps([malo]), encoding="utf-8")
        with pytest.raises(ValidationError):
            UsuarioRepository(db).listar()

    def test_rol_desconocido_no_se_carga(self, db_temporal):
        doc = _doc("ALUMNO", "x@labelec.es", grupo_id="g1")
        modelo = UsuarioRepository(db)._a_modelo({**doc, "rol": "ALUMNO"})
        assert type(modelo) is Alumno
        with pytest.raises(ValidationError):  # un rol que no existe no pasa la validación
            UsuarioRepository(db)._a_modelo({**doc, "rol": "INVITADO"})

    def test_archivo_vacio_o_inexistente(self, db_temporal):
        (db_temporal / "auth.json").write_text("", encoding="utf-8")
        assert UsuarioRepository(db).listar() == []
        (db_temporal / "auth.json").unlink()
        assert UsuarioRepository(db).listar() == []


class TestGuardado:
    def test_se_guarda_serializado_y_con_email_normalizado(self, crear_usuario, db_temporal):
        u = crear_usuario("PROFESOR", email="Luis@LABELEC.es", asignaturas_ids=["a1"])
        guardado = json.loads((db_temporal / "auth.json").read_text(encoding="utf-8"))[0]
        assert guardado["id"] == str(u.id)
        assert guardado["email"] == "luis@labelec.es"
        assert guardado["rol"] == "PROFESOR"
        assert isinstance(guardado["creado_en"], str)
        assert guardado["password_hash"].startswith("$2b$")
        assert PASSWORD not in json.dumps(guardado)

    def test_email_duplicado(self, crear_usuario):
        from auth.errors import EmailYaRegistrado
        crear_usuario("ALUMNO", email="dup@labelec.es")
        with pytest.raises(EmailYaRegistrado):
            crear_usuario("PROFESOR", email="DUP@labelec.es")

    def test_cambio_de_rol_cambia_la_clase(self, crear_usuario):
        repo = UsuarioRepository(db)
        u = crear_usuario("ALUMNO")
        assert isinstance(repo.actualizar(u.id, {"rol": "PROFESOR"}), Profesor)

    def test_cambio_de_rol_sin_campos_obligatorios_falla(self, crear_usuario):
        u = crear_usuario("PROFESOR")
        with pytest.raises(ValidationError):  # un alumno necesita grupo_id
            UsuarioRepository(db).actualizar(u.id, {"rol": "ALUMNO"})


class TestCargaAlArrancar:
    def test_lifespan_crea_las_colecciones(self, client, db_temporal):
        for nombre in ("auth", "turnos", "reservas", "materiales", "puestos", "partes_incidente"):
            assert (db_temporal / f"{nombre}.json").exists()

    def test_crea_el_admin_inicial_desde_variables_de_entorno(self, db_temporal, monkeypatch):
        from fastapi.testclient import TestClient
        from main import app
        monkeypatch.setenv("ADMIN_EMAIL", "jefe@labelec.es")
        monkeypatch.setenv("ADMIN_PASSWORD", "AdminInicial1")
        with TestClient(app) as c:
            admins = UsuarioRepository(db).listar(rol=Role.ADMIN)
            assert [a.email for a in admins] == ["jefe@labelec.es"]
            headers = login(c, "jefe@labelec.es", "AdminInicial1")
            assert c.get(url("/auth/me"), headers=headers).json()["rol"] == "ADMIN"
        # Al volver a arrancar no se duplica
        with TestClient(app):
            assert len(UsuarioRepository(db).listar(rol=Role.ADMIN)) == 1

    def test_sin_variables_no_crea_admin(self, client):
        assert UsuarioRepository(db).listar(rol=Role.ADMIN) == []

    def test_usuario_cargado_puede_iniciar_sesion(self, auth_json, client):
        headers = login(client, "prof@labelec.es")
        me = client.get(url("/auth/me"), headers=headers).json()
        assert me["email"] == "prof@labelec.es" and me["rol"] == "PROFESOR"
        assert "password_hash" not in me

    def test_login_actualiza_ultimo_acceso(self, auth_json, client):
        assert UsuarioRepository(db).por_email("alu@labelec.es").ultimo_acceso is None
        login(client, "alu@labelec.es")
        assert UsuarioRepository(db).por_email("alu@labelec.es").ultimo_acceso is not None


def test_user_base_es_modelo_comun():
    assert issubclass(Administrador, User) and issubclass(Profesor, User) and issubclass(Alumno, User)
