"""API de autenticación y gestión de usuarios: /services/v1/auth."""
import jwt

from conftest import PASSWORD, login, url


def _registro(**extra):
    datos = {"email": "nuevo@labelec.es", "password": "Password1", "nombre": "Ana", "apellidos": "López",
             "grupo_id": "g1"}
    return {**datos, **extra}


class TestRegistroYLogin:
    def test_register_responde_preflight_cors_desde_el_navegador(self, client):
        r = client.options(
            url("/auth/register"),
            headers={
                "Origin": "http://localhost:8081",
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "content-type",
            },
        )
        assert r.status_code == 200
        assert r.headers["access-control-allow-origin"] == "*"
        assert "POST" in r.headers["access-control-allow-methods"]

    def test_registro_crea_alumno_y_devuelve_token(self, client):
        r = client.post(url("/auth/register"), json=_registro())
        assert r.status_code == 201
        body = r.json()
        assert body["token_type"] == "bearer" and body["expires_in"] == 3600
        assert body["usuario"]["rol"] == "ALUMNO"
        me = client.get(url("/auth/me"), headers={"Authorization": f"Bearer {body['access_token']}"})
        assert me.json()["email"] == "nuevo@labelec.es"

    def test_registro_no_permite_elegir_rol(self, client):
        r = client.post(url("/auth/register"), json=_registro(rol="ADMIN"))
        assert r.status_code == 422

    def test_registro_email_repetido(self, client):
        client.post(url("/auth/register"), json=_registro())
        r = client.post(url("/auth/register"), json=_registro(email="NUEVO@labelec.es"))
        assert r.status_code == 409

    def test_registro_password_corta_o_email_invalido(self, client):
        assert client.post(url("/auth/register"), json=_registro(password="corta")).status_code == 422
        assert client.post(url("/auth/register"), json=_registro(email="no-es-email")).status_code == 422

    def test_login_correcto_y_contenido_del_jwt(self, client, crear_usuario):
        u = crear_usuario("PROFESOR", email="prof@labelec.es")
        r = client.post(url("/auth/token"), data={"username": "prof@labelec.es", "password": PASSWORD})
        assert r.status_code == 200
        payload = jwt.decode(r.json()["access_token"], options={"verify_signature": False})
        assert payload["sub"] == str(u.id) and payload["rol"] == "PROFESOR"
        assert "turnos:gestionar_propios" in payload["scopes"]
        assert "usuarios:gestionar" not in payload["scopes"]
        assert {"exp", "iat", "jti"} <= payload.keys()

    def test_login_incorrecto_devuelve_401_con_cabecera(self, client, crear_usuario):
        crear_usuario("ALUMNO", email="a@labelec.es")
        for user, pw in [("a@labelec.es", "mala"), ("nadie@labelec.es", PASSWORD)]:
            r = client.post(url("/auth/token"), data={"username": user, "password": pw})
            assert r.status_code == 401
            assert r.headers["www-authenticate"] == "Bearer"
            assert r.json()["detail"] == "Email o contraseña incorrectos"

    def test_login_cuenta_desactivada_devuelve_403(self, client, crear_usuario):
        crear_usuario("ALUMNO", email="off@labelec.es", activo=False)
        r = client.post(url("/auth/token"), data={"username": "off@labelec.es", "password": PASSWORD})
        assert r.status_code == 403


class TestToken:
    def test_sin_token_o_token_falso(self, client):
        assert client.get(url("/auth/me")).status_code == 401
        r = client.get(url("/auth/me"), headers={"Authorization": "Bearer abc.def.ghi"})
        assert r.status_code == 401 and r.headers["www-authenticate"] == "Bearer"

    def test_token_firmado_con_otra_clave(self, client, alumno):
        falso = jwt.encode({"sub": alumno.id, "rol": "ADMIN", "scopes": [], "iat": 0, "exp": 9999999999, "jti": "x"},
                           "otra-clave-distinta-de-al-menos-32-bytes", algorithm="HS256")
        assert client.get(url("/auth/me"), headers={"Authorization": f"Bearer {falso}"}).status_code == 401

    def test_token_caducado(self, client, alumno):
        from auth.security import TokenService
        caducado = TokenService(expira_min=-1).crear_token(alumno.usuario)
        r = client.get(url("/auth/me"), headers={"Authorization": f"Bearer {caducado}"})
        assert r.status_code == 401 and "caducado" in r.json()["detail"]

    def test_usuario_desactivado_pierde_el_acceso_aunque_el_token_siga_vigente(self, client, admin, alumno):
        client.patch(url(f"/auth/users/{alumno.id}/estado"), json={"activo": False}, headers=admin.headers)
        assert client.get(url("/auth/me"), headers=alumno.headers).status_code == 403

    def test_logout_revoca_el_token(self, client, alumno):
        assert client.post(url("/auth/logout"), headers=alumno.headers).status_code == 204
        r = client.get(url("/auth/me"), headers=alumno.headers)
        assert r.status_code == 401 and "cerrado" in r.json()["detail"]


class TestCuentaPropia:
    def test_editar_perfil(self, client, alumno):
        r = client.patch(url("/auth/me"), json={"nombre": "Lucía"}, headers=alumno.headers)
        assert r.status_code == 200 and r.json()["nombre"] == "Lucía" and r.json()["apellidos"] == "Prueba"

    def test_perfil_no_permite_cambiar_rol(self, client, alumno):
        assert client.patch(url("/auth/me"), json={"rol": "ADMIN"}, headers=alumno.headers).status_code == 422

    def test_cambiar_password(self, client, alumno):
        r = client.patch(url("/auth/me/password"), json={"password_actual": "mala", "password_nueva": "OtraClave9"},
                         headers=alumno.headers)
        assert r.status_code == 400
        r = client.patch(url("/auth/me/password"), json={"password_actual": PASSWORD, "password_nueva": "OtraClave9"},
                         headers=alumno.headers)
        assert r.status_code == 204
        login(client, alumno.usuario.email, "OtraClave9")


class TestGestionUsuarios:
    def test_solo_admin(self, client, alumno, cuenta):
        profesor = cuenta("PROFESOR")
        for c in (alumno, profesor):
            assert client.get(url("/auth/users"), headers=c.headers).status_code == 403

    def test_crear_profesor_y_admin(self, client, admin):
        r = client.post(url("/auth/users"), headers=admin.headers, json={
            "email": "luis@labelec.es", "password_temporal": "Temporal1", "nombre": "Luis", "apellidos": "García",
            "rol": "PROFESOR", "datos_rol": {"departamento": "Electrónica", "asignaturas_ids": ["a1"]}})
        assert r.status_code == 201 and r.json()["rol"] == "PROFESOR"
        login(client, "luis@labelec.es", "Temporal1")

        r = client.post(url("/auth/users"), headers=admin.headers, json={
            "email": "tec@labelec.es", "password_temporal": "Temporal1", "nombre": "T", "apellidos": "T",
            "rol": "ADMIN", "datos_rol": {"tipo": "TECNICO"}})
        assert r.status_code == 201

    def test_crear_sin_datos_del_rol_da_422(self, client, admin):
        r = client.post(url("/auth/users"), headers=admin.headers, json={
            "email": "x@labelec.es", "password_temporal": "Temporal1", "nombre": "X", "apellidos": "Y", "rol": "ADMIN"})
        assert r.status_code == 422 and "tipo" in r.json()["detail"]

    def test_listar_filtrar_y_ver(self, client, admin, cuenta):
        prof = cuenta("PROFESOR")
        cuenta("ALUMNO")
        todos = client.get(url("/auth/users"), headers=admin.headers).json()
        assert len(todos) == 3 and all("password_hash" not in u for u in todos)
        profes = client.get(url("/auth/users?rol=PROFESOR"), headers=admin.headers).json()
        assert [u["id"] for u in profes] == [prof.id]
        assert client.get(url(f"/auth/users/{prof.id}"), headers=admin.headers).json()["rol"] == "PROFESOR"
        assert client.get(url("/auth/users/00000000-0000-0000-0000-000000000000"),
                          headers=admin.headers).status_code == 404

    def test_cambiar_rol(self, client, admin, alumno):
        r = client.patch(url(f"/auth/users/{alumno.id}"), headers=admin.headers,
                         json={"rol": "PROFESOR", "datos_rol": {"asignaturas_ids": ["a1"]}})
        assert r.status_code == 200 and r.json()["rol"] == "PROFESOR"

    def test_no_se_puede_dejar_el_sistema_sin_admin(self, client, admin):
        r = client.patch(url(f"/auth/users/{admin.id}/estado"), json={"activo": False}, headers=admin.headers)
        assert r.status_code == 400
        r = client.patch(url(f"/auth/users/{admin.id}"), headers=admin.headers,
                         json={"rol": "PROFESOR", "datos_rol": {}})
        assert r.status_code == 400

    def test_reset_password(self, client, admin, alumno):
        r = client.post(url(f"/auth/users/{alumno.id}/reset-password"), headers=admin.headers)
        temporal = r.json()["password_temporal"]
        assert r.status_code == 200 and len(temporal) >= 12
        login(client, alumno.usuario.email, temporal)


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}
