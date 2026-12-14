from auth.repository import UsuarioRepository
from auth.security import PasswordHasher
from core.database import db
from seed_demo import DEMO_PASSWORD, crear_o_actualizar_cuentas_demo


def test_crea_cuentas_demo_para_los_tres_roles(db_temporal):
    cuentas = crear_o_actualizar_cuentas_demo(db)

    assert {cuenta["rol"] for cuenta in cuentas} == {"ADMIN", "PROFESOR", "ALUMNO"}
    assert {cuenta["email"] for cuenta in cuentas} == {
        "admin@labelec.es",
        "profesor@labelec.es",
        "alumno@labelec.es",
    }
    assert {cuenta["password"] for cuenta in cuentas} == {DEMO_PASSWORD}

    repo = UsuarioRepository(db)
    hasher = PasswordHasher()
    for cuenta in cuentas:
        usuario = repo.por_email(cuenta["email"])
        assert usuario is not None
        assert usuario.activo
        assert hasher.verificar(DEMO_PASSWORD, usuario.password_hash)


def test_seeder_es_idempotente(db_temporal):
    primera = crear_o_actualizar_cuentas_demo(db)
    segunda = crear_o_actualizar_cuentas_demo(db)

    repo = UsuarioRepository(db)
    assert len(primera) == 3
    assert len(segunda) == 3
    assert len(repo.listar()) == 3
