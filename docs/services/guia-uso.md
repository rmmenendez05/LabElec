# Guía de uso: diagramas, backend, API y tests

<div align="center">

[![Backend](https://img.shields.io/badge/FastAPI-API-009688?logo=fastapi&logoColor=white)](../../services/main.py)
[![Tests](https://img.shields.io/badge/Pytest-suite-0A9EDC?logo=pytest&logoColor=white)](../../services/tests)
[![Draw.io](https://img.shields.io/badge/Diagramas-draw.io-F08705)](arquitectura.drawio)

</div>

[← Arquitectura](arquitectura.md) · [Guía de modelos](guia-modelos.md) · [Base JSON](guia-base-datos-json.md)

> [!TIP]
> **Guía práctica:** comienza por los diagramas, continúa con el arranque y termina con las pruebas de API.

Esta guía explica cómo trabajar con la documentación y con el backend de LabElec. Contenido:

1. [Diagramas draw.io](#1-diagramas-drawio): dónde están, cómo abrirlos, cómo leerlos y cómo editarlos.
2. [Arrancar el backend](#2-arrancar-el-backend).
3. [Usar la API](#3-usar-la-api): Swagger y un recorrido completo con `curl`.
4. [Tests](#4-tests).

Antes de leer esta guía conviene ver la visión general en [arquitectura.md](arquitectura.md).

---

## 1. Diagramas draw.io

### 1.1 Qué hay

| Archivo | Páginas |
|---|---|
| [`arquitectura.drawio`](arquitectura.drawio) | 1. Módulos y capas · 2. Modelo de datos (colecciones) |
| [`auth/modulo-autenticacion.drawio`](auth/modulo-autenticacion.drawio) | 1. Clases · 2. Casos de uso · 3. Flujo de acceso · 4. Matriz de permisos |
| [`turnos/modulo-turnos.drawio`](turnos/modulo-turnos.drawio) | 1. Clases · 2. Flujo: crear o editar un turno |
| [`acceso-libre/modulo-acceso-libre.drawio`](acceso-libre/modulo-acceso-libre.drawio) | 1. Clases · 2. Flujo: reservar plaza |
| [`inventario/modulo-inventario.drawio`](inventario/modulo-inventario.drawio) | 1. Clases · 2. Flujo: préstamo y devolución |
| [`puestos/modulo-puestos.drawio`](puestos/modulo-puestos.drawio) | 1. Clases · 2. Flujo: incidencia → parte → reparación |

Cada `.drawio` va acompañado de un `.md` en la misma carpeta, que explica el modelo, las reglas de negocio, los permisos y la API. **El diagrama es el resumen visual y el MD es la referencia.** Si no coinciden, manda el MD, y hay que corregir el diagrama.

### 1.2 Cómo abrirlos

Hay tres formas. Las tres abren y guardan el mismo archivo:

- **VS Code** (recomendado): con la extensión *Draw.io Integration* (`hediet.vscode-drawio`), que ya tienes instalada. Basta con abrir el `.drawio` desde el explorador. Las páginas aparecen como pestañas en la parte inferior del editor.
- **App de escritorio**: [draw.io Desktop](https://github.com/jgraph/drawio-desktop/releases). Archivo → Abrir.
- **Navegador**: [app.diagrams.net](https://app.diagrams.net). *Open Existing Diagram* → elegir el archivo, o arrastrarlo a la ventana. No hace falta cuenta.

### 1.3 Cómo leerlos

Todos los diagramas usan la misma leyenda, que está dibujada en la parte inferior de cada página de clases:

| Color | Significado |
|---|---|
| Azul | **Dominio**: lo que se guarda en la base de datos (`model.py`) |
| Amarillo | **Enumeración** (`StrEnum`) |
| Rojo | **Seguridad / RBAC**: permisos, dependencias de FastAPI |
| Verde | **Servicio / repositorio** (`service.py`, `repository.py`) |
| Morado | **Endpoints** (`router.py`), con su prefijo `/services/v1/<modulo>` |
| Gris | **DTO**: modelos de entrada y salida (`schemas.py`) |
| Blanco discontinuo | **Externo / otro módulo**: clases que se usan pero se definen en otro sitio |

| Flecha | Significado |
|---|---|
| Continua, punta abierta, con texto | Asociación: el texto es el campo y la cardinalidad (`profesor 1`, `0..*`) |
| Continua, punta triangular hueca | Herencia (`Turno` hereda de `FranjaHoraria`) |
| Con rombo relleno en el origen | Composición: la parte vive dentro del todo (`MaterialRequerido` dentro de `Asignatura`) |
| Discontinua | Dependencia o uso (`usa`, `Depends`, `consulta`) |

En los **flujos**, las cajas tienen este significado:

- Morado: la petición HTTP que inicia el flujo.
- Rombo amarillo: una comprobación. Si se cumple, el flujo sigue hacia abajo (`sí`).
- Rojo: la respuesta de error cuando la comprobación no se cumple (`no`).
- Verde: la respuesta correcta.

Las comprobaciones están en el mismo orden en que las hace el servicio.

Dentro de cada caja de clase, `+` indica público, `-` indica privado, la primera sección son los atributos y la segunda los métodos.

### 1.4 Cómo editarlos

- Para **mover cajas** sin romper las flechas, arrastra la caja: las flechas se reajustan solas. Para cambiar el recorrido de una flecha, selecciónala y arrastra sus puntos intermedios.
- Para **editar el texto**, haz doble clic en la caja. Los atributos se separan con saltos de línea y las secciones con una línea horizontal; para mantener el formato, copia el de una caja parecida.
- Para **añadir una clase** con el mismo estilo, selecciona una caja del color que quieras, cópiala con Ctrl+C y Ctrl+V, y cambia el texto.
- Para **añadir una página**, usa el `+` de la barra de pestañas inferior. Nómbrala con su número: `3. Flujo: …`.
- Al cambiar una regla de negocio, actualiza **en el mismo cambio** el código, el MD del módulo y la página de flujo.

### 1.5 Exportar a imagen

Para la memoria o una presentación, usa Archivo → Exportar como → PNG o SVG y elige la página. Si marcas **«Incluir una copia de mi diagrama»**, el PNG o SVG se puede volver a abrir y editar en draw.io.

---

## 2. Arrancar el backend

### 2.1 Instalación (una vez)

Desde la carpeta `services/`:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1            # en Git Bash: source .venv/Scripts/activate
pip install -r requirements.txt
```

### 2.2 Variables de entorno

| Variable | Para qué | Valor por defecto |
|---|---|---|
| `JWT_SECRET` | Clave con la que se firman los tokens. **Ponla siempre**, de al menos 32 caracteres | Una aleatoria por arranque (los tokens dejan de valer al reiniciar) |
| `JWT_EXPIRA_MIN` | Minutos de validez del token | `60` |
| `ADMIN_EMAIL`, `ADMIN_PASSWORD` | Crean el primer administrador al arrancar, si no hay ninguno activo | Sin valor: no se crea ninguno |
| `BCRYPT_ROUNDS` | Coste de bcrypt. Solo se baja en los tests | `12` |

En PowerShell:

```powershell
$env:JWT_SECRET = "cambia-esto-por-una-clave-larga-y-aleatoria-de-32+"
$env:ADMIN_EMAIL = "admin@labelec.es"
$env:ADMIN_PASSWORD = "AdminLabElec1"
```

### 2.3 Arrancar

```powershell
cd services
python main.py
```

El servidor queda en `http://127.0.0.1:8000`. Ejecútalo **siempre desde `services/`**: si no, fallan los imports (`core`, `auth`…).

Al arrancar, el `lifespan` hace dos cosas:

- Crea en `services/data/` los JSON vacíos de todas las colecciones que falten.
- Crea el administrador inicial si están definidas `ADMIN_EMAIL` y `ADMIN_PASSWORD`.

Para empezar con los datos vacíos, para el servidor y borra los archivos de `services/data/`.

---

## 3. Usar la API

Todas las rutas empiezan por **`/services/v1/<modulo>`** (ver [arquitectura.md](arquitectura.md#convención-de-rutas)).

### 3.1 Desde Swagger (lo más cómodo)

1. Abre `http://127.0.0.1:8000/docs`.
2. Pulsa **Authorize**, escribe el email en *username* y la contraseña en *password*, y pulsa *Authorize*. Swagger llama a `POST /services/v1/auth/token` y añade el token a todas las peticiones.
3. Despliega cualquier endpoint, pulsa *Try it out*, rellena los campos y pulsa *Execute*.

Los endpoints están agrupados por módulo: `auth`, `turnos (R1)`, `acceso libre (R2)`, `inventario (R3)` y `puestos (R4)`.

### 3.2 Recorrido completo con `curl`

Este recorrido prueba los cuatro requisitos de principio a fin. Está escrito para **Git Bash**. En PowerShell, usa `curl.exe` en lugar de `curl` y comillas dobles escapadas en el JSON.

```bash
API=http://127.0.0.1:8000/services/v1

# --- Login del administrador inicial (ADMIN_EMAIL / ADMIN_PASSWORD) ---
ADMIN=$(curl -s -X POST $API/auth/token -d "username=admin@labelec.es&password=AdminLabElec1" \
        | python -c "import sys,json; print(json.load(sys.stdin)['access_token'])")
H="Authorization: Bearer $ADMIN"
J="Content-Type: application/json"

# --- R1: asignatura, grupo, profesor y turno ---
curl -s -X POST $API/turnos/asignaturas -H "$H" -H "$J" -d '{"codigo":"ELEC1","nombre":"Electrónica I"}'
#   → copia el "id" de la respuesta en ASIG
curl -s -X POST $API/turnos/grupos -H "$H" -H "$J" -d '{"nombre":"A","asignatura_id":"'$ASIG'"}'
#   → GRUPO
curl -s -X POST $API/auth/users -H "$H" -H "$J" -d '{"email":"luis@labelec.es","password_temporal":"Temporal1",
     "nombre":"Luis","apellidos":"García","rol":"PROFESOR","datos_rol":{"asignaturas_ids":["'$ASIG'"]}}'
#   → PROF
curl -s -X POST $API/turnos -H "$H" -H "$J" -d '{"asignatura_id":"'$ASIG'","grupo_id":"'$GRUPO'",
     "profesor_id":"'$PROF'","dia":"LUNES","hora_inicio":"09:00","hora_fin":"11:00"}'
curl -s $API/turnos/semana -H "$H"                      # calendario semanal

# --- R4: puestos ---
curl -s -X POST $API/puestos -H "$H" -H "$J" -d '{"codigo":"P01","fila":0,"columna":0,"equipos":["Osciloscopio"]}'
#   → PUESTO

# --- R2: franja libre y reserva de un alumno ---
curl -s -X POST $API/acceso-libre/franjas -H "$H" -H "$J" \
     -d '{"dia":"MARTES","hora_inicio":"16:00","hora_fin":"18:00","aforo_maximo":20}'
#   → FRANJA
ALU=$(curl -s -X POST $API/auth/register -H "$J" -d '{"email":"ana@labelec.es","password":"Alumna123",
      "nombre":"Ana","apellidos":"López","grupo_id":"'$GRUPO'"}' \
      | python -c "import sys,json; print(json.load(sys.stdin)['access_token'])")
curl -s -X POST $API/acceso-libre/reservas -H "Authorization: Bearer $ALU" -H "$J" \
     -d '{"franja_id":"'$FRANJA'","fecha":"2026-12-15","puesto_id":"'$PUESTO'"}'
curl -s "$API/acceso-libre/disponibilidad?fecha=2026-12-15" -H "$H"
curl -s "$API/puestos/mapa?fecha=2026-12-15&hora=17:00" -H "$H"   # P01 aparece RESERVADO

# --- R3: material y préstamo ---
curl -s -X POST $API/inventario/materiales -H "$H" -H "$J" \
     -d '{"nombre":"Resistencia 1k","categoria":"Pasivos","ubicacion":"Armario A","cantidad":100,"stock_minimo":20}'
#   → MAT
curl -s -X POST $API/inventario/prestamos -H "$H" -H "$J" \
     -d '{"material_id":"'$MAT'","usuario_id":"<id de Ana>","cantidad":85}'
curl -s $API/inventario/avisos-stock -H "$H"            # aparece con STOCK_BAJO (quedan 15 ≤ 20)

# --- R4: incidencia y parte ---
curl -s -X POST $API/puestos/incidencias -H "Authorization: Bearer $ALU" -H "$J" \
     -d '{"puesto_id":"'$PUESTO'","descripcion":"El osciloscopio no enciende"}'
#   → INC
curl -s -X POST $API/puestos/partes -H "$H" -H "$J" \
     -d '{"puesto_id":"'$PUESTO'","titulo":"Osciloscopio roto","incidencias_ids":["'$INC'"]}'
#   → PARTE  (el puesto pasa a AVERIADO)
curl -s -X POST $API/puestos/partes/$PARTE/cierre -H "$H" -H "$J" -d '{"resolucion":"Fusible cambiado"}'
#   (el puesto vuelve a LIBRE)
```

### 3.3 Errores

Las respuestas de error tienen siempre la forma `{"detail": "…"}`. La tabla de códigos está en [arquitectura.md](arquitectura.md#4-errores). Los más habituales:

- `401` → falta el token o ha caducado. Vuelve a hacer login.
- `403` → tu rol no puede hacer eso, o el recurso no es tuyo.
- `409` → choca con algo que ya existe: un solapamiento, el aforo, el stock o un código repetido.
- `422` → datos mal formados; el `detail` dice qué campo falla.

### 3.4 Desde la app (Expo)

La URL base de la API se configura en `EXPO_PUBLIC_API_URL`, por ejemplo `http://192.168.1.50:8000/services/v1`. El `ApiClient` añade `Authorization: Bearer <token>` a cada petición. Ver [auth/modulo-autenticacion.md](auth/modulo-autenticacion.md#6-frontend-expo).

> En un móvil físico, `127.0.0.1` es el propio móvil. Arranca el backend con `uvicorn main:app --host 0.0.0.0` y usa la IP del ordenador.

---

## 4. Tests

### 4.1 Ejecutarlos

Desde `services/`, con el entorno virtual activado:

```powershell
python -m pytest                       # todos
python -m pytest tests/test_turnos_api.py           # un archivo
python -m pytest -k solapamientos      # los que contienen esa palabra en el nombre
python -m pytest -x -vv                # parar en el primer fallo, con detalle
```

Los tests **no tocan `services/data/`**. Cada test redirige la base de datos a una carpeta temporal vacía (fixture `db_temporal` de `tests/conftest.py`), así que se pueden ejecutar con el servidor arrancado y en cualquier orden.

### 4.2 Qué cubre cada archivo

| Archivo | Qué comprueba |
|---|---|
| `test_carga_usuarios.py` | Carga de usuarios: cada rol del `auth.json` se lee con su clase (`Administrador`, `Profesor`, `Alumno`) y sus campos propios. También los tipos (UUID, fechas), el email normalizado, los documentos no válidos, el archivo vacío, el guardado serializado sin la contraseña en claro, el admin inicial desde variables de entorno (sin duplicarse) y el login de un usuario cargado |
| `test_auth_api.py` | Registro, login, contenido del JWT, token falso, caducado o revocado (logout), cuenta desactivada, perfil, cambio de contraseña y gestión de usuarios por el administrador |
| `test_turnos_api.py` | Asignaturas y grupos, permisos por rol, propiedad de los turnos, **solapamientos** (casos límite), choque con franjas libres, edición, calendario semanal y asignación de puestos |
| `test_acceso_libre_api.py` | Franjas sin clase, **aforo**, una reserva por alumno, fechas válidas, puestos reservados o averiados, cancelación y visibilidad. Las reglas que dependen de la hora se prueban con un reloj fijo |
| `test_inventario_api.py` | Búsqueda y filtros, unidades y estado calculado, **préstamos y devoluciones**, defectos (marcar, reportar, resolver, reparar), baja lógica, avisos de stock y necesidades por asignatura |
| `test_puestos_api.py` | Lista y **mapa** (OCUPADO por turno, RESERVADO por reserva, AVERIADO), ciclo **incidencia → parte → cierre** y visibilidad por rol |
| `test_unitarios.py` | Piezas sueltas: `solapan()`, `DiaSemana`, matriz de permisos y propiedad, bcrypt, JWT, `Repository[M]` y `Material` |

### 4.3 Escribir un test nuevo

Las fixtures de `conftest.py` crean usuarios con su token:

```python
from conftest import url

def test_profesor_ve_el_calendario(client, cuenta):
    prof = cuenta("PROFESOR", asignaturas_ids=["a1"])   # usuario + cabeceras con su token
    r = client.get(url("/turnos/semana"), headers=prof.headers)
    assert r.status_code == 200
```

| Fixture | Qué da |
|---|---|
| `client` | `TestClient` de la app, con el `lifespan` ejecutado |
| `admin`, `alumno` | Una cuenta ya creada con su token: `.usuario`, `.id`, `.headers` |
| `cuenta(rol, **campos)` | Crea una cuenta del rol que quieras |
| `crear_usuario(rol, **campos)` | Solo crea el usuario en la base de datos, sin hacer login |
| `db_temporal` | La carpeta temporal donde están los JSON de ese test |

Funciones auxiliares:

- `url("/turnos")` añade el prefijo `/services/v1`.
- `proxima_fecha(DiaSemana.MARTES)` devuelve el próximo martes, útil para reservas.
- `login(client, email)` hace login y devuelve las cabeceras con el token.
