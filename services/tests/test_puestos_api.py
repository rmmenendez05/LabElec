"""API de puestos (R4): /services/v1/puestos."""
import pytest

from conftest import proxima_fecha, url
from core.horario import DiaSemana


def _puesto(client, admin, codigo="P01", fila=0, columna=0, **extra):
    r = client.post(url("/puestos"), headers=admin.headers, json={"codigo": codigo, "fila": fila, "columna": columna, **extra})
    assert r.status_code == 201, r.text
    return r.json()


@pytest.fixture
def puesto(client, admin):
    return _puesto(client, admin, equipos=["Osciloscopio", "Fuente"])


class TestPuestos:
    def test_alta_y_lista_ordenada(self, client, admin, alumno):
        _puesto(client, admin, "p03", 1, 0)
        _puesto(client, admin, "P02", 0, 1)
        _puesto(client, admin, "P01", 0, 0)
        lista = client.get(url("/puestos"), headers=alumno.headers).json()
        assert [p["codigo"] for p in lista] == ["P01", "P02", "P03"]  # código en mayúsculas
        assert all(p["estado"] == "LIBRE" for p in lista)

    def test_codigo_y_posicion_unicos(self, client, admin, puesto):
        assert client.post(url("/puestos"), headers=admin.headers,
                           json={"codigo": "p01", "fila": 5, "columna": 5}).status_code == 409
        assert client.post(url("/puestos"), headers=admin.headers,
                           json={"codigo": "P99", "fila": 0, "columna": 0}).status_code == 409

    def test_solo_admin_gestiona(self, client, alumno, cuenta, puesto):
        for c in (alumno, cuenta("PROFESOR")):
            assert client.post(url("/puestos"), headers=c.headers,
                               json={"codigo": "X", "fila": 9, "columna": 9}).status_code == 403
            assert client.patch(url(f"/puestos/{puesto['id']}/estado"), headers=c.headers,
                                json={"estado": "AVERIADO"}).status_code == 403

    def test_editar_estado_y_baja(self, client, admin, puesto):
        r = client.patch(url(f"/puestos/{puesto['id']}"), headers=admin.headers, json={"nombre": "Mesa ventana"})
        assert r.json()["nombre"] == "Mesa ventana"
        r = client.patch(url(f"/puestos/{puesto['id']}/estado"), headers=admin.headers, json={"estado": "AVERIADO"})
        assert r.json()["estado"] == "AVERIADO"
        assert client.get(url("/puestos?estado=AVERIADO"), headers=admin.headers).json()[0]["id"] == puesto["id"]
        assert client.delete(url(f"/puestos/{puesto['id']}"), headers=admin.headers).status_code == 204
        assert client.get(url("/puestos"), headers=admin.headers).json() == []


class TestMapa:
    def test_estado_actual_segun_turnos_y_reservas(self, client, admin, alumno):
        libre = _puesto(client, admin, "P01", 0, 0)
        en_clase = _puesto(client, admin, "P02", 0, 1)
        reservado = _puesto(client, admin, "P03", 0, 2)
        roto = _puesto(client, admin, "P04", 0, 3)
        client.patch(url(f"/puestos/{roto['id']}/estado"), headers=admin.headers, json={"estado": "AVERIADO"})

        # Turno los lunes 9-11 con el puesto P02
        asig = client.post(url("/turnos/asignaturas"), headers=admin.headers, json={"codigo": "A", "nombre": "A"}).json()
        g = client.post(url("/turnos/grupos"), headers=admin.headers, json={"nombre": "G", "asignatura_id": asig["id"]}).json()
        prof = client.post(url("/auth/users"), headers=admin.headers, json={
            "email": "p@labelec.es", "password_temporal": "Temporal1", "nombre": "P", "apellidos": "P",
            "rol": "PROFESOR", "datos_rol": {}}).json()
        turno = client.post(url("/turnos"), headers=admin.headers, json={
            "asignatura_id": asig["id"], "grupo_id": g["id"], "profesor_id": prof["id"], "dia": "LUNES",
            "hora_inicio": "09:00", "hora_fin": "11:00", "puestos_ids": [en_clase["id"]]}).json()

        # Franja libre los lunes 16-18 y reserva del puesto P03
        franja = client.post(url("/acceso-libre/franjas"), headers=admin.headers,
                             json={"dia": "LUNES", "hora_inicio": "16:00", "hora_fin": "18:00", "aforo_maximo": 5}).json()
        lunes = proxima_fecha(DiaSemana.LUNES)
        reserva = client.post(url("/acceso-libre/reservas"), headers=alumno.headers,
                              json={"franja_id": franja["id"], "fecha": lunes.isoformat(),
                                    "puesto_id": reservado["id"]}).json()

        def mapa(hora):
            r = client.get(url(f"/puestos/mapa?fecha={lunes.isoformat()}&hora={hora}"), headers=alumno.headers)
            return {p["puesto"]["codigo"]: p for p in r.json()}

        a_las_10 = mapa("10:00")
        assert {k: v["estado_actual"] for k, v in a_las_10.items()} == {
            "P01": "LIBRE", "P02": "OCUPADO", "P03": "LIBRE", "P04": "AVERIADO"}
        assert a_las_10["P02"]["turno_id"] == turno["id"]

        a_las_17 = mapa("17:00")
        assert {k: v["estado_actual"] for k, v in a_las_17.items()} == {
            "P01": "LIBRE", "P02": "LIBRE", "P03": "RESERVADO", "P04": "AVERIADO"}
        assert a_las_17["P03"]["reserva_id"] == reserva["id"]

        # Al cancelar la reserva, el puesto vuelve a estar libre
        client.post(url(f"/acceso-libre/reservas/{reserva['id']}/cancelar"), headers=alumno.headers)
        assert mapa("17:00")["P03"]["estado_actual"] == "LIBRE"
        assert libre["estado"] == "LIBRE"

    def test_mapa_sin_parametros_usa_ahora(self, client, alumno, admin, puesto):
        r = client.get(url("/puestos/mapa"), headers=alumno.headers)
        assert r.status_code == 200 and r.json()[0]["puesto"]["id"] == puesto["id"]


class TestIncidenciasYPartes:
    def _notificar(self, client, cuenta, puesto, texto="No enciende"):
        r = client.post(url("/puestos/incidencias"), headers=cuenta.headers,
                        json={"puesto_id": puesto["id"], "descripcion": texto})
        assert r.status_code == 201, r.text
        return r.json()

    def test_ciclo_completo(self, client, admin, alumno, cuenta, puesto):
        prof = cuenta("PROFESOR")
        inc = self._notificar(client, alumno, puesto)
        assert inc["estado"] == "NOTIFICADA" and inc["autor_id"] == alumno.id

        # El alumno no puede abrir partes; el profesor sí
        datos = {"puesto_id": puesto["id"], "titulo": "Fuente rota", "incidencias_ids": [inc["id"]], "prioridad": "ALTA"}
        assert client.post(url("/puestos/partes"), headers=alumno.headers, json=datos).status_code == 403
        r = client.post(url("/puestos/partes"), headers=prof.headers, json=datos)
        assert r.status_code == 201
        parte = r.json()
        assert parte["estado"] == "ABIERTO" and parte["abierto_por"] == prof.id
        assert client.get(url(f"/puestos/{puesto['id']}"), headers=alumno.headers).json()["estado"] == "AVERIADO"
        assert client.get(url(f"/puestos/incidencias/{inc['id']}"), headers=alumno.headers).json()["estado"] == "EN_PARTE"

        # Gestionar: solo admin
        assert client.patch(url(f"/puestos/partes/{parte['id']}"), headers=prof.headers,
                            json={"estado": "EN_REPARACION"}).status_code == 403
        r = client.patch(url(f"/puestos/partes/{parte['id']}"), headers=admin.headers,
                         json={"estado": "EN_REPARACION", "tecnico_id": admin.id})
        assert r.status_code == 200 and r.json()["tecnico_id"] == admin.id

        # Cerrar
        r = client.post(url(f"/puestos/partes/{parte['id']}/cierre"), headers=admin.headers,
                        json={"resolucion": "Fuente sustituida"})
        assert r.status_code == 200 and r.json()["estado"] == "CERRADO" and r.json()["cerrado_en"]
        assert client.get(url(f"/puestos/{puesto['id']}"), headers=admin.headers).json()["estado"] == "LIBRE"
        assert client.get(url(f"/puestos/incidencias/{inc['id']}"), headers=admin.headers).json()["estado"] == "RESUELTA"
        assert client.post(url(f"/puestos/partes/{parte['id']}/cierre"), headers=admin.headers,
                           json={"resolucion": "otra vez"}).status_code == 409

    def test_puesto_sigue_averiado_si_queda_otro_parte(self, client, admin, puesto):
        p1 = client.post(url("/puestos/partes"), headers=admin.headers, json={"puesto_id": puesto["id"], "titulo": "A"}).json()
        client.post(url("/puestos/partes"), headers=admin.headers, json={"puesto_id": puesto["id"], "titulo": "B"})
        client.post(url(f"/puestos/partes/{p1['id']}/cierre"), headers=admin.headers, json={"resolucion": "ok"})
        assert client.get(url(f"/puestos/{puesto['id']}"), headers=admin.headers).json()["estado"] == "AVERIADO"

    def test_parte_sin_inhabilitar(self, client, admin, puesto):
        client.post(url("/puestos/partes"), headers=admin.headers,
                    json={"puesto_id": puesto["id"], "titulo": "Revisión", "inhabilitar_puesto": False})
        assert client.get(url(f"/puestos/{puesto['id']}"), headers=admin.headers).json()["estado"] == "LIBRE"

    def test_validaciones_de_parte(self, client, admin, alumno, puesto):
        otro = _puesto(client, admin, "P02", 0, 1)
        inc = self._notificar(client, alumno, puesto)
        r = client.post(url("/puestos/partes"), headers=admin.headers,
                        json={"puesto_id": otro["id"], "titulo": "X", "incidencias_ids": [inc["id"]]})
        assert r.status_code == 422 and "otro puesto" in r.json()["detail"]
        client.post(url("/puestos/partes"), headers=admin.headers,
                    json={"puesto_id": puesto["id"], "titulo": "X", "incidencias_ids": [inc["id"]]})
        r = client.post(url("/puestos/partes"), headers=admin.headers,
                        json={"puesto_id": puesto["id"], "titulo": "Y", "incidencias_ids": [inc["id"]]})
        assert r.status_code == 422  # ya está EN_PARTE

    def test_tecnico_debe_ser_admin_y_no_se_cierra_por_patch(self, client, admin, alumno, puesto):
        parte = client.post(url("/puestos/partes"), headers=admin.headers,
                            json={"puesto_id": puesto["id"], "titulo": "X"}).json()
        assert client.patch(url(f"/puestos/partes/{parte['id']}"), headers=admin.headers,
                            json={"tecnico_id": alumno.id}).status_code == 422
        assert client.patch(url(f"/puestos/partes/{parte['id']}"), headers=admin.headers,
                            json={"estado": "CERRADO"}).status_code == 422

    def test_visibilidad_de_incidencias(self, client, admin, cuenta, puesto):
        a1, a2, prof = cuenta("ALUMNO"), cuenta("ALUMNO"), cuenta("PROFESOR")
        i1 = self._notificar(client, a1, puesto)
        self._notificar(client, a2, puesto)
        assert [i["id"] for i in client.get(url("/puestos/incidencias"), headers=a1.headers).json()] == [i1["id"]]
        assert client.get(url(f"/puestos/incidencias/{i1['id']}"), headers=a2.headers).status_code == 403
        assert len(client.get(url("/puestos/incidencias"), headers=prof.headers).json()) == 2
        assert client.get(url("/puestos/partes"), headers=a1.headers).status_code == 403

    def test_descartar_incidencia(self, client, admin, alumno, puesto):
        inc = self._notificar(client, alumno, puesto)
        assert client.post(url(f"/puestos/incidencias/{inc['id']}/descartar"), headers=alumno.headers).status_code == 403
        r = client.post(url(f"/puestos/incidencias/{inc['id']}/descartar"), headers=admin.headers)
        assert r.json()["estado"] == "DESCARTADA"
        assert client.post(url(f"/puestos/incidencias/{inc['id']}/descartar"), headers=admin.headers).status_code == 409

    def test_incidencia_en_puesto_inexistente(self, client, alumno):
        r = client.post(url("/puestos/incidencias"), headers=alumno.headers, json={"puesto_id": "x", "descripcion": "y"})
        assert r.status_code == 404
