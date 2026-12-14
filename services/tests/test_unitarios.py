"""Tests unitarios sin API: horario, permisos, hasher, tokens y repositorio genérico."""
from datetime import date, time

import pytest
from pydantic import ValidationError

from core.horario import DiaSemana, FranjaHoraria, solapan
from auth.model import Role


class TestHorario:
    @pytest.mark.parametrize("a,b,esperado", [
        (("09:00", "11:00"), ("10:00", "12:00"), True),
        (("09:00", "11:00"), ("11:00", "12:00"), False),
        (("09:00", "11:00"), ("08:00", "09:00"), False),
        (("09:00", "11:00"), ("09:30", "10:00"), True),
    ])
    def test_solapan(self, a, b, esperado):
        t = lambda s: time.fromisoformat(s)  # noqa: E731
        assert solapan(t(a[0]), t(a[1]), t(b[0]), t(b[1])) is esperado
        assert solapan(t(b[0]), t(b[1]), t(a[0]), t(a[1])) is esperado  # simétrico

    def test_dia_de_fecha(self):
        assert DiaSemana.de_fecha(date(2026, 12, 14)) == DiaSemana.LUNES
        assert DiaSemana.de_fecha(date(2026, 12, 18)) == DiaSemana.VIERNES
        assert DiaSemana.de_fecha(date(2026, 12, 19)) is None  # sábado

    def test_franja_valida(self):
        with pytest.raises(ValidationError):
            FranjaHoraria(dia="LUNES", hora_inicio="10:00", hora_fin="10:00")
        f = FranjaHoraria(dia="LUNES", hora_inicio="10:00", hora_fin="12:00")
        assert f.cubre(time(10)) and f.cubre(time(11, 59)) and not f.cubre(time(12))
        assert f.texto() == "LUNES 10:00-12:00"


class TestPermisos:
    def test_matriz(self):
        from auth.permisos import Permiso as P, PoliticaAcceso as PA
        assert PA.tiene_permiso(Role.ADMIN, P.USUARIOS_GESTIONAR)
        assert not PA.tiene_permiso(Role.ADMIN, P.RESERVAS_CREAR_PROPIAS)  # el admin no reserva para sí
        assert PA.tiene_permiso(Role.PROFESOR, P.PARTES_ABRIR)
        assert not PA.tiene_permiso(Role.PROFESOR, P.PARTES_GESTIONAR)
        assert PA.tiene_permiso(Role.ALUMNO, P.MATERIAL_REPORTAR_DEFECTUOSO)
        assert not PA.tiene_permiso(Role.ALUMNO, P.MATERIAL_MARCAR_DEFECTUOSO)
        assert not PA.tiene_permiso(Role.ALUMNO, P.STOCK_AVISOS_VER)

    def test_propiedad(self, crear_usuario):
        from auth.permisos import Permiso as P, PoliticaAcceso as PA
        prof = crear_usuario("PROFESOR")
        admin = crear_usuario("ADMIN")
        suyo, ajeno = {"profesor_id": str(prof.id)}, {"profesor_id": "otro"}
        assert PA.puede(prof, P.TURNOS_GESTIONAR_PROPIOS, suyo)
        assert not PA.puede(prof, P.TURNOS_GESTIONAR_PROPIOS, ajeno)
        assert PA.puede(admin, P.TURNOS_GESTIONAR_PROPIOS, ajeno)  # alcance total
        prof.activo = False
        assert not PA.puede(prof, P.TURNOS_GESTIONAR_PROPIOS, suyo)

    def test_metodos_del_usuario(self, crear_usuario):
        from auth.permisos import Permiso as P
        alu = crear_usuario("ALUMNO", nombre="Ana", apellidos="Ruiz")
        assert alu.nombre_completo() == "Ana Ruiz"
        assert alu.tiene_permiso(P.RESERVAS_CREAR_PROPIAS)
        publico = alu.to_publico()
        assert publico.id == str(alu.id) and not hasattr(publico, "password_hash")


class TestSeguridad:
    def test_hasher(self):
        from auth.security import PasswordHasher
        h = PasswordHasher(rondas=4)
        hashed = h.hash("Contraseña1")
        assert hashed != "Contraseña1" and h.verificar("Contraseña1", hashed)
        assert not h.verificar("otra", hashed)
        assert not h.verificar("x", "no-es-un-hash")

    def test_token_ida_y_vuelta(self, crear_usuario):
        from auth.errors import TokenInvalido
        from auth.security import TokenService
        ts = TokenService("clave-de-pruebas-de-al-menos-32-bytes!!", expira_min=5)
        u = crear_usuario("PROFESOR")
        payload = ts.decodificar(ts.crear_token(u))
        assert payload.sub == str(u.id) and payload.rol == Role.PROFESOR
        assert payload.exp - payload.iat == 300
        with pytest.raises(TokenInvalido):
            TokenService("otra-clave-de-pruebas-de-al-menos-32-b").decodificar(ts.crear_token(u))

    def test_password_de_mas_de_72_bytes_se_rechaza(self):
        from auth.schemas import CambioPasswordRequest
        with pytest.raises(ValidationError):
            CambioPasswordRequest(password_actual="x", password_nueva="ñ" * 40)  # 80 bytes


class TestRepositorioGenerico:
    def test_crud_y_filtros_con_tipos(self):
        from core.database import db
        from puestos.model import EstadoPuesto, Puesto
        from puestos.repository import PuestoRepository
        repo = PuestoRepository(db)
        p = repo.crear(Puesto(codigo="P1", fila=0, columna=0))
        repo.crear(Puesto(codigo="P2", fila=0, columna=1, estado=EstadoPuesto.AVERIADO))
        assert repo.por_id(p.id).codigo == "P1"
        assert [x.codigo for x in repo.listar(estado=EstadoPuesto.AVERIADO)] == ["P2"]  # enum → texto
        assert repo.actualizar(p.id, {"nombre": "Ventana"}).nombre == "Ventana"
        with pytest.raises(ValidationError):
            repo.actualizar(p.id, {"fila": -1})
        assert repo.actualizar("no-existe", {"nombre": "x"}) is None
        assert repo.eliminar(p.id) and repo.por_id(p.id) is None

    def test_filtro_por_fecha(self):
        from datetime import datetime
        from core.database import db
        from acceso_libre.model import Reserva
        from acceso_libre.repository import ReservaRepository
        repo = ReservaRepository(db)
        repo.crear(Reserva(franja_id="f", fecha=date(2026, 12, 15), alumno_id="a", creada_en=datetime.now()))
        assert len(repo.listar(fecha=date(2026, 12, 15))) == 1  # date → "2026-12-15"
        assert repo.listar(fecha=date(2026, 12, 16)) == []

    def test_material_unidades_coherentes(self):
        from inventario.model import EstadoMaterial, Material
        m = Material(nombre="x", categoria="c", ubicacion="u", cantidad=10, defectuosos=3, prestados=2, stock_minimo=5)
        assert m.disponible == 5 and m.estado == EstadoMaterial.STOCK_BAJO
        with pytest.raises(ValidationError):
            Material(nombre="x", categoria="c", ubicacion="u", cantidad=1, defectuosos=1, prestados=1)
