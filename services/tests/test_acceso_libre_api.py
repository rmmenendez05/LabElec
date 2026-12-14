"""API de acceso libre (R2): /services/v1/acceso-libre."""
from datetime import date, datetime, time, timedelta

import pytest

from conftest import proxima_fecha, url
from core.database import db
from core.errors import Conflicto
from core.horario import DiaSemana

MARTES = proxima_fecha(DiaSemana.MARTES)


@pytest.fixture
def franja(client, admin):
    r = client.post(url("/acceso-libre/franjas"), headers=admin.headers,
                    json={"dia": "MARTES", "hora_inicio": "16:00", "hora_fin": "18:00", "aforo_maximo": 2})
    assert r.status_code == 201, r.text
    return r.json()


def _reservar(client, cuenta, franja, fecha=MARTES, **extra):
    return client.post(url("/acceso-libre/reservas"), headers=cuenta.headers,
                       json={"franja_id": franja["id"], "fecha": fecha.isoformat(), **extra})


class TestFranjas:
    def test_solo_admin_configura(self, client, alumno, cuenta):
        prof = cuenta("PROFESOR")
        for c in (alumno, prof):
            r = client.post(url("/acceso-libre/franjas"), headers=c.headers,
                            json={"dia": "MARTES", "hora_inicio": "16:00", "hora_fin": "18:00", "aforo_maximo": 2})
            assert r.status_code == 403

    def test_todos_ven_las_franjas(self, client, franja, alumno):
        r = client.get(url("/acceso-libre/franjas"), headers=alumno.headers)
        assert [f["id"] for f in r.json()] == [franja["id"]]

    def test_no_se_solapa_con_otra_franja_ni_con_turnos(self, client, admin, franja):
        r = client.post(url("/acceso-libre/franjas"), headers=admin.headers,
                        json={"dia": "MARTES", "hora_inicio": "17:00", "hora_fin": "19:00", "aforo_maximo": 5})
        assert r.status_code == 409
        # Un turno de clase el miércoles impide una franja que coincida
        asig = client.post(url("/turnos/asignaturas"), headers=admin.headers, json={"codigo": "A", "nombre": "A"}).json()
        g = client.post(url("/turnos/grupos"), headers=admin.headers, json={"nombre": "G", "asignatura_id": asig["id"]}).json()
        prof = client.post(url("/auth/users"), headers=admin.headers, json={
            "email": "p@labelec.es", "password_temporal": "Temporal1", "nombre": "P", "apellidos": "P",
            "rol": "PROFESOR", "datos_rol": {}}).json()
        client.post(url("/turnos"), headers=admin.headers, json={
            "asignatura_id": asig["id"], "grupo_id": g["id"], "profesor_id": prof["id"],
            "dia": "MIERCOLES", "hora_inicio": "09:00", "hora_fin": "11:00"})
        r = client.post(url("/acceso-libre/franjas"), headers=admin.headers,
                        json={"dia": "MIERCOLES", "hora_inicio": "10:00", "hora_fin": "12:00", "aforo_maximo": 5})
        assert r.status_code == 409 and "turno" in r.json()["detail"]

    def test_aforo_minimo_y_horas_validas(self, client, admin):
        base = {"dia": "JUEVES", "hora_inicio": "16:00", "hora_fin": "18:00"}
        assert client.post(url("/acceso-libre/franjas"), headers=admin.headers,
                           json={**base, "aforo_maximo": 0}).status_code == 422
        assert client.post(url("/acceso-libre/franjas"), headers=admin.headers,
                           json={**base, "hora_fin": "15:00", "aforo_maximo": 3}).status_code == 422

    def test_no_se_borra_ni_reduce_aforo_con_reservas_futuras(self, client, admin, alumno, franja):
        _reservar(client, alumno, franja)
        assert client.delete(url(f"/acceso-libre/franjas/{franja['id']}"), headers=admin.headers).status_code == 409
        r = client.patch(url(f"/acceso-libre/franjas/{franja['id']}"), headers=admin.headers, json={"activa": False})
        assert r.status_code == 409
        r = client.patch(url(f"/acceso-libre/franjas/{franja['id']}"), headers=admin.headers, json={"aforo_maximo": 5})
        assert r.status_code == 200 and r.json()["aforo_maximo"] == 5

    def test_borrar_franja_sin_reservas(self, client, admin, franja):
        assert client.delete(url(f"/acceso-libre/franjas/{franja['id']}"), headers=admin.headers).status_code == 204


class TestReservas:
    def test_reservar_y_disponibilidad(self, client, alumno, franja):
        r = _reservar(client, alumno, franja)
        assert r.status_code == 201 and r.json()["estado"] == "ACTIVA"
        disp = client.get(url(f"/acceso-libre/disponibilidad?fecha={MARTES.isoformat()}"), headers=alumno.headers).json()
        assert len(disp) == 1
        assert (disp[0]["plazas_ocupadas"], disp[0]["plazas_libres"]) == (1, 1)

    def test_aforo_maximo(self, client, cuenta, franja):
        a1, a2, a3 = cuenta("ALUMNO"), cuenta("ALUMNO"), cuenta("ALUMNO")
        assert _reservar(client, a1, franja).status_code == 201
        assert _reservar(client, a2, franja).status_code == 201
        r = _reservar(client, a3, franja)
        assert r.status_code == 409 and "Aforo" in r.json()["detail"]
        # Otra semana sí hay sitio
        assert _reservar(client, a3, franja, fecha=proxima_fecha(DiaSemana.MARTES, 2)).status_code == 201

    def test_una_reserva_por_alumno(self, client, alumno, franja):
        _reservar(client, alumno, franja)
        assert _reservar(client, alumno, franja).status_code == 409

    def test_fecha_no_valida(self, client, alumno, franja):
        assert _reservar(client, alumno, franja, fecha=MARTES + timedelta(days=1)).status_code == 422  # miércoles
        assert _reservar(client, alumno, franja, fecha=MARTES - timedelta(days=7 * 52)).status_code == 422  # pasada

    def test_solo_alumnos_reservan(self, client, admin, cuenta, franja):
        for c in (admin, cuenta("PROFESOR")):
            assert _reservar(client, c, franja).status_code == 403

    def test_reserva_de_puesto(self, client, admin, cuenta, franja):
        p = client.post(url("/puestos"), headers=admin.headers, json={"codigo": "P01", "fila": 0, "columna": 0}).json()
        a1, a2 = cuenta("ALUMNO"), cuenta("ALUMNO")
        assert _reservar(client, a1, franja, puesto_id=p["id"]).status_code == 201
        r = _reservar(client, a2, franja, puesto_id=p["id"])
        assert r.status_code == 409 and "reservado" in r.json()["detail"]
        disp = client.get(url(f"/acceso-libre/disponibilidad?fecha={MARTES.isoformat()}"), headers=a2.headers).json()
        assert disp[0]["puestos_libres"] == []

    def test_no_se_reserva_puesto_averiado(self, client, admin, alumno, franja):
        p = client.post(url("/puestos"), headers=admin.headers, json={"codigo": "P01", "fila": 0, "columna": 0}).json()
        client.patch(url(f"/puestos/{p['id']}/estado"), headers=admin.headers, json={"estado": "AVERIADO"})
        assert _reservar(client, alumno, franja, puesto_id=p["id"]).status_code == 409

    def test_cancelar_libera_la_plaza(self, client, cuenta, franja):
        a1, a2, a3 = cuenta("ALUMNO"), cuenta("ALUMNO"), cuenta("ALUMNO")
        r1 = _reservar(client, a1, franja).json()
        _reservar(client, a2, franja)
        r = client.post(url(f"/acceso-libre/reservas/{r1['id']}/cancelar"), headers=a1.headers)
        assert r.status_code == 200 and r.json()["estado"] == "CANCELADA"
        assert _reservar(client, a3, franja).status_code == 201
        assert client.post(url(f"/acceso-libre/reservas/{r1['id']}/cancelar"), headers=a1.headers).status_code == 409

    def test_alumno_solo_ve_y_cancela_las_suyas(self, client, admin, cuenta, franja):
        a1, a2 = cuenta("ALUMNO"), cuenta("ALUMNO")
        r1 = _reservar(client, a1, franja).json()
        _reservar(client, a2, franja)
        assert [r["id"] for r in client.get(url("/acceso-libre/reservas"), headers=a1.headers).json()] == [r1["id"]]
        assert client.get(url(f"/acceso-libre/reservas/{r1['id']}"), headers=a2.headers).status_code == 403
        assert client.post(url(f"/acceso-libre/reservas/{r1['id']}/cancelar"), headers=a2.headers).status_code == 403
        assert len(client.get(url("/acceso-libre/reservas"), headers=admin.headers).json()) == 2
        assert client.post(url(f"/acceso-libre/reservas/{r1['id']}/cancelar"), headers=admin.headers).status_code == 200

    def test_profesor_no_gestiona_reservas(self, client, cuenta, franja):
        assert client.get(url("/acceso-libre/reservas"), headers=cuenta("PROFESOR").headers).status_code == 403

    def test_admin_asigna_puesto_a_reserva(self, client, admin, alumno, franja):
        p = client.post(url("/puestos"), headers=admin.headers, json={"codigo": "P01", "fila": 0, "columna": 0}).json()
        res = _reservar(client, alumno, franja).json()
        r = client.patch(url(f"/acceso-libre/reservas/{res['id']}/puesto"), headers=admin.headers,
                         json={"puesto_id": p["id"]})
        assert r.status_code == 200 and r.json()["puesto_id"] == p["id"]
        assert client.patch(url(f"/acceso-libre/reservas/{res['id']}/puesto"), headers=alumno.headers,
                            json={"puesto_id": None}).status_code == 403


class TestReglasConReloj:
    """Reglas que dependen de la hora actual, probadas en el servicio con un reloj fijo."""

    def test_no_se_cancela_una_franja_ya_empezada(self, alumno, franja):
        from acceso_libre.schemas import ReservaCreate
        from acceso_libre.service import ReservaService
        antes = datetime.combine(MARTES, time(10, 0))
        reserva = ReservaService.desde_db(db, ahora=lambda: antes).crear(
            ReservaCreate(franja_id=franja["id"], fecha=MARTES), alumno.usuario)
        durante = datetime.combine(MARTES, time(16, 30))
        with pytest.raises(Conflicto):
            ReservaService.desde_db(db, ahora=lambda: durante).cancelar(reserva.id, alumno.usuario)

    def test_no_se_reserva_una_franja_de_hoy_ya_terminada(self, alumno, franja):
        from acceso_libre.schemas import ReservaCreate
        from acceso_libre.service import ReservaService
        from core.errors import DatosInvalidos
        tarde = datetime.combine(MARTES, time(19, 0))
        with pytest.raises(DatosInvalidos):
            ReservaService.desde_db(db, ahora=lambda: tarde).crear(
                ReservaCreate(franja_id=franja["id"], fecha=MARTES), alumno.usuario)

    def test_disponibilidad_en_fin_de_semana_esta_vacia(self, franja):
        from acceso_libre.service import FranjaService
        sabado = proxima_fecha(DiaSemana.LUNES) - timedelta(days=2)
        assert sabado.weekday() == 5
        assert FranjaService.desde_db(db).disponibilidad(sabado) == []


def test_fecha_de_hoy_util():
    assert MARTES > date.today() and MARTES.weekday() == 1
