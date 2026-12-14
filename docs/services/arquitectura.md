# Arquitectura del backend (LabElec Services)

<div align="center">

[![FastAPI](https://img.shields.io/badge/FastAPI-0.168-009688?logo=fastapi&logoColor=white)](../../services/main.py)
[![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)](../../services/requirements.txt)
[![Data](https://img.shields.io/badge/Persistencia-JSON-323330)](../../services/core/database.py)

</div>

[← Índice](../../README.md) · [Frontend](../frontend/frontend.md) · [Diagrama](arquitectura.drawio)

> [!NOTE]
> **Referencia arquitectónica:** módulos, rutas comunes, capas, errores y modelo de datos del backend.

Backend en **FastAPI** para la Práctica 3 (`docs/requisitos/`). Persiste en archivos JSON con `JsonDatabase` (ver [guia-base-datos-json.md](guia-base-datos-json.md)).

Diagramas: [`arquitectura.drawio`](arquitectura.drawio), con dos páginas:

1. **Módulos y capas**: qué paquetes hay y de cuáles depende cada uno.
2. **Modelo de datos**: las colecciones JSON y las referencias entre ellas.

Cómo abrirlos y editarlos: [guia-uso.md](guia-uso.md#1-diagramas-drawio).

---

## 1. Módulos

| Módulo (paquete) | Requisito | Ruta base | Documento |
|---|---|---|---|
| `auth` | Roles y acceso | `/services/v1/auth` (usuarios en `/services/v1/auth/users`) | [auth/modulo-autenticacion.md](auth/modulo-autenticacion.md) |
| `turnos` | R1 Turnos de profesores y asignaturas | `/services/v1/turnos` | [turnos/modulo-turnos.md](turnos/modulo-turnos.md) |
| `acceso_libre` | R2 Turnos de acceso libre | `/services/v1/acceso-libre` | [acceso-libre/modulo-acceso-libre.md](acceso-libre/modulo-acceso-libre.md) |
| `inventario` | R3 Inventario | `/services/v1/inventario` | [inventario/modulo-inventario.md](inventario/modulo-inventario.md) |
| `puestos` | R4 Puestos de trabajo | `/services/v1/puestos` | [puestos/modulo-puestos.md](puestos/modulo-puestos.md) |

### Convención de rutas

Todas las rutas siguen el patrón **`/services/v1/<modulo>/<recurso>`**:

- `services`: agrupa todos los servicios del backend.
- `v1`: versión de la API. Si un cambio rompe la compatibilidad, se publica `v2` sin retirar `v1`. El prefijo está en un solo sitio: `core/constants.py` (`API_PREFIX`).
- `<modulo>`: el nombre del módulo en minúsculas y con guiones (`acceso-libre`), aunque el paquete de Python use guion bajo (`acceso_libre`).
- Los recursos van en plural (`/turnos`, `/reservas`, `/materiales`) y se identifican con `/{id}`.
- Las acciones que no son un CRUD se modelan como subrecursos con `POST`: `/reservas/{id}/cancelar`, `/prestamos/{id}/devolucion`, `/partes/{id}/cierre`.

`GET /health` queda fuera del prefijo porque es una sonda de infraestructura.

## 2. Capas de cada módulo

```text
services/<modulo>/
├── __init__.py
├── model.py        # lo que se guarda en JSON (Pydantic) + enums
├── schemas.py      # DTOs de entrada (Create/Update) y salida (Publico, Detalle…)
├── repository.py   # única capa que toca `db`; dict ⇄ modelo
├── service.py      # reglas de negocio; lanza ApiError (404, 409, 422…)
└── router.py       # endpoints; permisos con Depends(require_permiso(...))
```

- **Los routers no tienen lógica.** Validan la entrada con Pydantic, comprueban el permiso y llaman al servicio.
- **Los servicios no conocen FastAPI.** Lanzan errores de `core/errors.py`, que tienen su propio código HTTP, y `main.py` los convierte en respuestas JSON `{"detail": "..."}`. Así los servicios se pueden probar sin servidor.
- **Un módulo usa otro solo a través de su repositorio.** Por ejemplo, `turnos` lee las franjas de `acceso_libre` para evitar solapamientos, pero nunca llama a sus endpoints.

### Código común (`core/`)

| Archivo | Contenido |
|---|---|
| `constants.py` | `API_PREFIX = "/services/v1"`, `DATA_DIR` y las colecciones que se crean al arrancar |
| `database.py` | `JsonDatabase` y la instancia global `db` |
| `repository.py` | `Repository[M]`: CRUD genérico con modelos Pydantic (`crear`, `por_id`, `listar`, `actualizar`, `eliminar`) |
| `errors.py` | `ApiError` y sus subclases: `NoEncontrado` (404), `Conflicto` (409), `DatosInvalidos` (422), `PermisoDenegado` (403)… |
| `horario.py` | `DiaSemana`, `FranjaHoraria` (día y horas, con validación) y `solapan()` |

## 3. Seguridad

Todos los endpoints, salvo `register`, `token` y `/health`, piden un **JWT** en `Authorization: Bearer <token>`. Los permisos se comprueban así:

1. **Por rol:** `Depends(require_permiso(Permiso.X))` consulta la matriz `PoliticaAcceso.PERMISOS_POR_ROL` (página 4 del diagrama de auth).
2. **Por propiedad**, en el servicio: «sus turnos», «sus reservas», «sus préstamos», «sus asignaturas». Se usa `PoliticaAcceso.puede(usuario, permiso, recurso)`, que deja pasar al administrador porque tiene el permiso de alcance total.

## 4. Errores

| Código | Cuándo |
|---|---|
| `400` | Operación no permitida en el estado actual (por ejemplo, desactivar al último administrador) |
| `401` | Sin token, token caducado o revocado, credenciales incorrectas (con `WWW-Authenticate: Bearer`) |
| `403` | Cuenta desactivada, falta de permiso o el recurso no es tuyo |
| `404` | El recurso, o uno al que se hace referencia, no existe |
| `409` | Conflicto: solapamiento, aforo completo, stock insuficiente, email o código repetido |
| `422` | Datos de entrada no válidos (Pydantic) o una regla de validación del servicio |

El cuerpo es siempre `{"detail": "mensaje legible"}`. Los `422` de Pydantic traen una lista en `detail`.
