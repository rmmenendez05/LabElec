"""API de turnos (R1): /services/v1/turnos."""
import pytest

from conftest import url


@pytest.fixture
def escenario(client, admin, cuenta):
    """Asignatura con dos grupos, un profesor que la imparte y otro que no."""
    asig = client.post(url("/turnos/asignaturas"), headers=admin.headers,
                       json={"codigo": "ELEC1", "nombre": "Electrónica I"}).json()
    otra = client.post(url("/turnos/asignaturas"), headers=admin.headers,
                       json={"codigo": "ELEC2", "nombre": "Electrónica II"}).json()
    g1 = client.post(url("/turnos/grupos"), headers=admin.headers, json={"nombre": "A", "asignatura_id": asig["id"]}).json()
    g2 = client.post(url("/turnos/grupos"), headers=admin.headers, json={"nombre": "B", "asignatura_id": asig["id"]}).json()
    g_otra = client.post(url("/turnos/grupos"), headers=admin.headers,
                         json={"nombre": "C", "asignatura_id": otra["id"]}).json()
    prof = cuenta("PROFESOR", nombre="Luis", apellidos="García", asignaturas_ids=[asig["id"]])
    prof2 = cuenta("PROFESOR", asignaturas_ids=[otra["id"]])
    return dict(asig=asig, otra=otra, g1=g1, g2=g2, g_otra=g_otra, prof=prof, prof2=prof2)


def _turno(e, **extra):
    datos = {"asignatura_id": e["asig"]["id"], "grupo_id": e["g1"]["id"], "profesor_id": e["prof"].id,
             "dia": "LUNES", "hora_inicio": "09:00", "hora_fin": "11:00"}
    return {**datos, **extra}


class TestAsignaturasYGrupos:
    def test_crud_asignatura(self, client, admin):
        a = client.post(url("/turnos/asignaturas"), headers=admin.headers, json={"codigo": "X1", "nombre": "X"})
        assert a.status_code == 201
        aid = a.json()["id"]
        assert client.patch(url(f"/turnos/asignaturas/{aid}"), headers=admin.headers,
                            json={"nombre": "Y"}).json()["nombre"] == "Y"
        assert client.delete(url(f"/turnos/asignaturas/{aid}"), headers=admin.headers).status_code == 204
        assert client.get(url(f"/turnos/asignaturas/{aid}"), headers=admin.headers).status_code == 404

    def test_codigo_unico(self, client, admin):
        client.post(url("/turnos/asignaturas"), headers=admin.headers, json={"codigo": "X1", "nombre": "X"})
        r = client.post(url("/turnos/asignaturas"), headers=admin.headers, json={"codigo": "x1", "nombre": "Z"})
        assert r.status_code == 409

    def test_no_se_borra_asignatura_con_grupos(self, client, admin, escenario):
        r = client.delete(url(f"/turnos/asignaturas/{escenario['asig']['id']}"), headers=admin.headers)
        assert r.status_code == 409

    def test_grupo_de_asignatura_inexistente(self, client, admin):
        r = client.post(url("/turnos/grupos"), headers=admin.headers, json={"nombre": "A", "asignatura_id": "nope"})
        assert r.status_code == 404

    def test_alumno_y_profesor_solo_leen(self, client, alumno, escenario):
        assert client.get(url("/turnos/asignaturas"), headers=alumno.headers).status_code == 200
        assert client.get(url(f"/turnos/grupos?asignatura_id={escenario['asig']['id']}"),
                          headers=alumno.headers).json()[0]["nombre"] == "A"
        for c in (alumno, escenario["prof"]):
            r = client.post(url("/turnos/asignaturas"), headers=c.headers, json={"codigo": "Z", "nombre": "Z"})
            assert r.status_code == 403


class TestTurnos:
    def test_admin_crea_turno_con_detalle(self, client, admin, escenario):
        r = client.post(url("/turnos"), headers=admin.headers, json=_turno(escenario))
        assert r.status_code == 201
        t = r.json()
        assert t["asignatura_nombre"] == "Electrónica I" and t["grupo_nombre"] == "A"
        assert t["profesor_nombre"] == "Luis García" and t["hora_inicio"] == "09:00:00"

    def test_profesor_crea_su_turno_sin_indicar_profesor(self, client, escenario):
        datos = _turno(escenario)
        del datos["profesor_id"]
        r = client.post(url("/turnos"), headers=escenario["prof"].headers, json=datos)
        assert r.status_code == 201 and r.json()["profesor_id"] == escenario["prof"].id

    def test_profesor_no_crea_turnos_de_otro_ni_de_asignaturas_ajenas(self, client, escenario):
        r = client.post(url("/turnos"), headers=escenario["prof"].headers,
                        json=_turno(escenario, profesor_id=escenario["prof2"].id))
        assert r.status_code == 403
        r = client.post(url("/turnos"), headers=escenario["prof2"].headers,
                        json=_turno(escenario, profesor_id=escenario["prof2"].id))
        assert r.status_code == 403  # no imparte Electrónica I

    def test_alumno_no_crea_turnos(self, client, alumno, escenario):
        assert client.post(url("/turnos"), headers=alumno.headers, json=_turno(escenario)).status_code == 403

    @pytest.mark.parametrize("ini,fin,esperado", [
        ("10:00", "12:00", 409),   # se solapa por el final
        ("08:00", "09:30", 409),   # se solapa por el principio
        ("09:30", "10:30", 409),   # dentro
        ("08:00", "12:00", 409),   # lo contiene
        ("11:00", "13:00", 201),   # justo después: no se solapa
        ("07:00", "09:00", 201),   # justo antes: no se solapa
    ])
    def test_solapamientos(self, client, admin, escenario, ini, fin, esperado):
        client.post(url("/turnos"), headers=admin.headers, json=_turno(escenario))
        r = client.post(url("/turnos"), headers=admin.headers,
                        json=_turno(escenario, grupo_id=escenario["g2"]["id"], hora_inicio=ini, hora_fin=fin))
        assert r.status_code == esperado, r.text
        if esperado == 409:
            assert "solapa" in r.json()["detail"]

    def test_otro_dia_no_se_solapa(self, client, admin, escenario):
        client.post(url("/turnos"), headers=admin.headers, json=_turno(escenario))
        r = client.post(url("/turnos"), headers=admin.headers, json=_turno(escenario, dia="MARTES"))
        assert r.status_code == 201

    def test_no_se_solapa_con_franja_de_acceso_libre(self, client, admin, escenario):
        client.post(url("/acceso-libre/franjas"), headers=admin.headers,
                    json={"dia": "LUNES", "hora_inicio": "10:00", "hora_fin": "12:00", "aforo_maximo": 10})
        r = client.post(url("/turnos"), headers=admin.headers, json=_turno(escenario))
        assert r.status_code == 409 and "acceso libre" in r.json()["detail"]

    def test_validaciones(self, client, admin, escenario):
        r = client.post(url("/turnos"), headers=admin.headers, json=_turno(escenario, hora_inicio="11:00",
                                                                             hora_fin="10:00"))
        assert r.status_code == 422
        r = client.post(url("/turnos"), headers=admin.headers, json=_turno(escenario, grupo_id=escenario["g_otra"]["id"]))
        assert r.status_code == 422 and "grupo" in r.json()["detail"]
        r = client.post(url("/turnos"), headers=admin.headers, json=_turno(escenario, profesor_id=admin.id))
        assert r.status_code == 422
        r = client.post(url("/turnos"), headers=admin.headers, json=_turno(escenario, dia="SABADO"))
        assert r.status_code == 422

    def test_editar_revalida_y_no_choca_consigo_mismo(self, client, admin, escenario):
        t1 = client.post(url("/turnos"), headers=admin.headers, json=_turno(escenario)).json()
        r = client.patch(url(f"/turnos/{t1['id']}"), headers=admin.headers, json={"hora_fin": "12:00"})
        assert r.status_code == 200 and r.json()["hora_fin"] == "12:00:00"
        t2 = client.post(url("/turnos"), headers=admin.headers,
                         json=_turno(escenario, grupo_id=escenario["g2"]["id"], hora_inicio="12:00",
                                     hora_fin="13:00")).json()
        r = client.patch(url(f"/turnos/{t2['id']}"), headers=admin.headers, json={"hora_inicio": "11:00"})
        assert r.status_code == 409

    def test_profesor_solo_edita_y_borra_los_suyos(self, client, admin, escenario):
        t = client.post(url("/turnos"), headers=admin.headers, json=_turno(escenario)).json()
        assert client.patch(url(f"/turnos/{t['id']}"), headers=escenario["prof2"].headers,
                            json={"dia": "MARTES"}).status_code == 403
        assert client.delete(url(f"/turnos/{t['id']}"), headers=escenario["prof2"].headers).status_code == 403
        assert client.patch(url(f"/turnos/{t['id']}"), headers=escenario["prof"].headers,
                            json={"dia": "MARTES"}).status_code == 200
        assert client.delete(url(f"/turnos/{t['id']}"), headers=escenario["prof"].headers).status_code == 204
        assert client.get(url(f"/turnos/{t['id']}"), headers=admin.headers).status_code == 404

    def test_lista_ordenada_filtros_y_calendario(self, client, admin, alumno, escenario):
        for dia, ini, fin in [("MIERCOLES", "09:00", "10:00"), ("LUNES", "12:00", "13:00"), ("LUNES", "09:00", "10:00")]:
            client.post(url("/turnos"), headers=admin.headers,
                        json=_turno(escenario, dia=dia, hora_inicio=ini, hora_fin=fin))
        lista = client.get(url("/turnos"), headers=alumno.headers).json()
        assert [(t["dia"], t["hora_inicio"]) for t in lista] == [
            ("LUNES", "09:00:00"), ("LUNES", "12:00:00"), ("MIERCOLES", "09:00:00")]
        assert len(client.get(url("/turnos?dia=LUNES"), headers=alumno.headers).json()) == 2

        semana = client.get(url("/turnos/semana"), headers=alumno.headers).json()
        assert list(semana) == ["LUNES", "MARTES", "MIERCOLES", "JUEVES", "VIERNES"]
        assert len(semana["LUNES"]) == 2 and semana["MARTES"] == []
        prof_semana = client.get(url(f"/turnos/semana?profesor_id={escenario['prof2'].id}"),
                                 headers=alumno.headers).json()
        assert all(v == [] for v in prof_semana.values())

    def test_asignar_puestos(self, client, admin, escenario):
        p = client.post(url("/puestos"), headers=admin.headers, json={"codigo": "P01", "fila": 0, "columna": 0}).json()
        t = client.post(url("/turnos"), headers=admin.headers, json=_turno(escenario)).json()
        r = client.put(url(f"/turnos/{t['id']}/puestos"), headers=escenario["prof"].headers,
                       json={"puestos_ids": [p["id"], p["id"]]})
        assert r.status_code == 200 and r.json()["puestos_ids"] == [p["id"]]
        assert client.put(url(f"/turnos/{t['id']}/puestos"), headers=escenario["prof2"].headers,
                          json={"puestos_ids": []}).status_code == 403
        assert client.put(url(f"/turnos/{t['id']}/puestos"), headers=admin.headers,
                          json={"puestos_ids": ["no-existe"]}).status_code == 404
