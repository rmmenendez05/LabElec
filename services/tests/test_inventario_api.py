"""API de inventario (R3): /services/v1/inventario."""
import pytest

from conftest import url


def _crear(client, admin, **extra):
    datos = {"nombre": "Resistencia 1k", "categoria": "Pasivos", "ubicacion": "Armario A", "cantidad": 100,
             "stock_minimo": 20}
    r = client.post(url("/inventario/materiales"), headers=admin.headers, json={**datos, **extra})
    assert r.status_code == 201, r.text
    return r.json()


@pytest.fixture
def material(client, admin):
    return _crear(client, admin)


class TestMaterial:
    def test_alta_con_campos_calculados(self, material):
        assert material["disponible"] == 100 and material["estado"] == "DISPONIBLE"
        assert material["defectuosos"] == 0 and material["prestados"] == 0

    def test_solo_admin_da_de_alta(self, client, alumno, cuenta):
        for c in (alumno, cuenta("PROFESOR")):
            r = client.post(url("/inventario/materiales"), headers=c.headers,
                            json={"nombre": "X", "categoria": "X", "ubicacion": "X", "cantidad": 1})
            assert r.status_code == 403

    def test_busqueda_y_filtros(self, client, admin, alumno):
        _crear(client, admin, nombre="Condensador 10uF", categoria="Pasivos", ubicacion="Armario B")
        _crear(client, admin, nombre="Osciloscopio", categoria="Instrumentos", ubicacion="Mesa 1", cantidad=4,
               stock_minimo=0, descripcion="Rigol de 2 canales")
        _crear(client, admin, nombre="LED rojo", categoria="Activos", ubicacion="Armario A", cantidad=5, stock_minimo=10)

        def nombres(query):
            return [m["nombre"] for m in client.get(url(f"/inventario/materiales{query}"), headers=alumno.headers).json()]

        assert nombres("") == ["Condensador 10uF", "LED rojo", "Osciloscopio"]
        assert nombres("?q=rigol") == ["Osciloscopio"]                      # busca en la descripción
        assert nombres("?q=CONDEN") == ["Condensador 10uF"]                 # sin mayúsculas
        assert nombres("?categoria=pasivos") == ["Condensador 10uF"]
        assert nombres("?ubicacion=Armario A") == ["LED rojo"]
        assert nombres("?estado=STOCK_BAJO") == ["LED rojo"]
        assert nombres("?categoria=Pasivos&q=led") == []
        cats = client.get(url("/inventario/categorias"), headers=alumno.headers).json()
        assert cats == ["Activos", "Instrumentos", "Pasivos"]

    def test_modificacion_y_coherencia_de_unidades(self, client, admin, material):
        r = client.patch(url(f"/inventario/materiales/{material['id']}"), headers=admin.headers,
                         json={"cantidad": 10, "ubicacion": "Armario C"})
        assert r.status_code == 200 and r.json()["estado"] == "STOCK_BAJO" and r.json()["ubicacion"] == "Armario C"
        client.post(url(f"/inventario/materiales/{material['id']}/defectuosos"), headers=admin.headers,
                    json={"cantidad": 8})
        r = client.patch(url(f"/inventario/materiales/{material['id']}"), headers=admin.headers, json={"cantidad": 5})
        assert r.status_code == 422  # habría más defectuosos que unidades

    def test_baja_logica(self, client, admin, alumno, material):
        assert client.delete(url(f"/inventario/materiales/{material['id']}"), headers=admin.headers).status_code == 204
        assert client.get(url("/inventario/materiales"), headers=alumno.headers).json() == []
        todos = client.get(url("/inventario/materiales?incluir_bajas=true"), headers=admin.headers).json()
        assert todos[0]["activo"] is False


class TestPrestamos:
    def _prestar(self, client, admin, material, usuario_id, cantidad=10):
        return client.post(url("/inventario/prestamos"), headers=admin.headers,
                           json={"material_id": material["id"], "usuario_id": usuario_id, "cantidad": cantidad})

    def test_prestamo_y_devolucion(self, client, admin, alumno, material):
        r = self._prestar(client, admin, material, alumno.id, 30)
        assert r.status_code == 201 and r.json()["estado"] == "ACTIVO"
        m = client.get(url(f"/inventario/materiales/{material['id']}"), headers=admin.headers).json()
        assert (m["prestados"], m["disponible"]) == (30, 70)

        r = client.post(url(f"/inventario/prestamos/{r.json()['id']}/devolucion"), headers=admin.headers,
                        json={"defectuosos": 2})
        assert r.status_code == 200 and r.json()["estado"] == "DEVUELTO"
        m = client.get(url(f"/inventario/materiales/{material['id']}"), headers=admin.headers).json()
        assert (m["prestados"], m["defectuosos"], m["disponible"]) == (0, 2, 98)
        assert client.post(url(f"/inventario/prestamos/{r.json()['id']}/devolucion"), headers=admin.headers,
                           json={}).status_code == 409

    def test_stock_insuficiente(self, client, admin, alumno, material):
        r = self._prestar(client, admin, material, alumno.id, 101)
        assert r.status_code == 409 and "insuficiente" in r.json()["detail"]

    def test_usuario_inexistente(self, client, admin, material):
        assert self._prestar(client, admin, material, "no-existe").status_code == 422

    def test_solo_admin_registra(self, client, alumno, material):
        assert self._prestar(client, alumno, material, alumno.id).status_code == 403

    def test_cada_uno_ve_sus_prestamos(self, client, admin, cuenta, material):
        a1, a2 = cuenta("ALUMNO"), cuenta("ALUMNO")
        p1 = self._prestar(client, admin, material, a1.id).json()
        self._prestar(client, admin, material, a2.id)
        assert [p["id"] for p in client.get(url("/inventario/prestamos"), headers=a1.headers).json()] == [p1["id"]]
        # Aunque pida los de otro, solo ve los suyos
        assert [p["id"] for p in client.get(url(f"/inventario/prestamos?usuario_id={a2.id}"),
                                            headers=a1.headers).json()] == [p1["id"]]
        assert client.get(url(f"/inventario/prestamos/{p1['id']}"), headers=a2.headers).status_code == 403
        assert len(client.get(url("/inventario/prestamos"), headers=admin.headers).json()) == 2

    def test_no_se_da_de_baja_con_prestamos_activos(self, client, admin, alumno, material):
        self._prestar(client, admin, material, alumno.id)
        assert client.delete(url(f"/inventario/materiales/{material['id']}"), headers=admin.headers).status_code == 409


class TestDefectos:
    def test_profesor_marca_y_admin_repara(self, client, admin, cuenta, material):
        prof = cuenta("PROFESOR")
        r = client.post(url(f"/inventario/materiales/{material['id']}/defectuosos"), headers=prof.headers,
                        json={"cantidad": 5})
        assert r.status_code == 200 and r.json()["defectuosos"] == 5
        assert client.post(url(f"/inventario/materiales/{material['id']}/reparaciones"), headers=prof.headers,
                           json={"cantidad": 5}).status_code == 403
        r = client.post(url(f"/inventario/materiales/{material['id']}/reparaciones"), headers=admin.headers,
                        json={"cantidad": 3})
        assert r.json()["defectuosos"] == 2
        assert client.post(url(f"/inventario/materiales/{material['id']}/reparaciones"), headers=admin.headers,
                           json={"cantidad": 3}).status_code == 409

    def test_no_se_marcan_mas_de_las_disponibles(self, client, admin, material):
        r = client.post(url(f"/inventario/materiales/{material['id']}/defectuosos"), headers=admin.headers,
                        json={"cantidad": 101})
        assert r.status_code == 409

    def test_alumno_solo_reporta_y_admin_resuelve(self, client, admin, alumno, material):
        assert client.post(url(f"/inventario/materiales/{material['id']}/defectuosos"), headers=alumno.headers,
                           json={"cantidad": 1}).status_code == 403
        r = client.post(url(f"/inventario/materiales/{material['id']}/reportes"), headers=alumno.headers,
                        json={"cantidad": 2, "descripcion": "No conducen"})
        assert r.status_code == 201 and r.json()["estado"] == "PENDIENTE"
        reporte = r.json()
        assert client.get(url("/inventario/reportes"), headers=alumno.headers).status_code == 403
        assert len(client.get(url("/inventario/reportes?estado=PENDIENTE"), headers=admin.headers).json()) == 1

        r = client.post(url(f"/inventario/reportes/{reporte['id']}/resolver"), headers=admin.headers,
                        json={"confirmar": True})
        assert r.json()["estado"] == "CONFIRMADO"
        m = client.get(url(f"/inventario/materiales/{material['id']}"), headers=admin.headers).json()
        assert m["defectuosos"] == 2
        assert client.post(url(f"/inventario/reportes/{reporte['id']}/resolver"), headers=admin.headers,
                           json={"confirmar": False}).status_code == 409

    def test_reporte_descartado_no_cambia_el_stock(self, client, admin, alumno, material):
        rep = client.post(url(f"/inventario/materiales/{material['id']}/reportes"), headers=alumno.headers,
                          json={"descripcion": "Creo que falla"}).json()
        client.post(url(f"/inventario/reportes/{rep['id']}/resolver"), headers=admin.headers, json={"confirmar": False})
        assert client.get(url(f"/inventario/materiales/{material['id']}"), headers=admin.headers).json()["defectuosos"] == 0


class TestStockYAsignaturas:
    @pytest.fixture
    def asignaturas(self, client, admin):
        a1 = client.post(url("/turnos/asignaturas"), headers=admin.headers, json={"codigo": "E1", "nombre": "E1"}).json()
        a2 = client.post(url("/turnos/asignaturas"), headers=admin.headers, json={"codigo": "E2", "nombre": "E2"}).json()
        return a1, a2

    def test_profesor_indica_material_de_sus_asignaturas(self, client, admin, cuenta, material, asignaturas):
        a1, a2 = asignaturas
        prof = cuenta("PROFESOR", asignaturas_ids=[a1["id"]])
        r = client.put(url(f"/inventario/asignaturas/{a1['id']}/materiales"), headers=prof.headers,
                       json={"materiales": [{"material_id": material["id"], "cantidad": 40}]})
        assert r.status_code == 200 and r.json()["materiales"][0]["cantidad"] == 40
        assert client.put(url(f"/inventario/asignaturas/{a2['id']}/materiales"), headers=prof.headers,
                          json={"materiales": []}).status_code == 403
        assert client.put(url(f"/inventario/asignaturas/{a1['id']}/materiales"), headers=prof.headers,
                          json={"materiales": [{"material_id": "nope", "cantidad": 1}]}).status_code == 404
        dup = [{"material_id": material["id"], "cantidad": 1}] * 2
        assert client.put(url(f"/inventario/asignaturas/{a1['id']}/materiales"), headers=admin.headers,
                          json={"materiales": dup}).status_code == 422
        ver = client.get(url(f"/inventario/asignaturas/{a1['id']}/materiales"), headers=prof.headers).json()
        assert ver["materiales"] == [{"material_id": material["id"], "cantidad": 40}]

    def test_avisos_de_stock(self, client, admin, cuenta, asignaturas):
        a1, a2 = asignaturas
        bajo = _crear(client, admin, nombre="Bajo", cantidad=5, stock_minimo=10)
        agotado = _crear(client, admin, nombre="Agotado", cantidad=0)
        corto = _crear(client, admin, nombre="Corto", cantidad=50, stock_minimo=5)
        _crear(client, admin, nombre="Sobra", cantidad=500, stock_minimo=5)
        client.put(url(f"/inventario/asignaturas/{a1['id']}/materiales"), headers=admin.headers,
                   json={"materiales": [{"material_id": corto["id"], "cantidad": 60}]})
        client.put(url(f"/inventario/asignaturas/{a2['id']}/materiales"), headers=admin.headers,
                   json={"materiales": [{"material_id": bajo["id"], "cantidad": 1}]})

        avisos = client.get(url("/inventario/avisos-stock"), headers=admin.headers).json()
        por_nombre = {a["material"]["nombre"]: a for a in avisos}
        assert set(por_nombre) == {"Bajo", "Agotado", "Corto"}
        assert por_nombre["Agotado"]["motivos"] == ["AGOTADO"]
        assert por_nombre["Bajo"]["motivos"] == ["STOCK_BAJO"]
        assert por_nombre["Corto"]["motivos"] == ["INSUFICIENTE_PARA_ASIGNATURA"]
        assert por_nombre["Corto"]["asignaturas"] == [a1["id"]]

        prof = cuenta("PROFESOR", asignaturas_ids=[a1["id"]])
        del_prof = client.get(url("/inventario/avisos-stock"), headers=prof.headers).json()
        assert [a["material"]["nombre"] for a in del_prof] == ["Corto"]
        assert agotado["estado"] == "AGOTADO"

    def test_alumno_no_ve_avisos(self, client, alumno):
        assert client.get(url("/inventario/avisos-stock"), headers=alumno.headers).status_code == 403
