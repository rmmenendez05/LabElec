# Guía: cómo crear modelos en LabElec Services

<div align="center">

[![Pydantic](https://img.shields.io/badge/Pydantic-v2-E92063)](../../services/auth/schemas.py)
[![FastAPI](https://img.shields.io/badge/FastAPI-API-009688?logo=fastapi&logoColor=white)](../../services/main.py)
[![Referencia](https://img.shields.io/badge/Nivel-avanzado-6F42C1)](.)

</div>

[← Arquitectura](arquitectura.md) · [Guía de uso](guia-uso.md) · [Base JSON](guia-base-datos-json.md)

> [!IMPORTANT]
> **Regla principal:** separa modelos de entrada, documentos internos y respuestas públicas.

Los **modelos** son clases de **Pydantic v2** que describen la forma de los datos. En este proyecto cumplen tres funciones:

1. **Validar** lo que llega a la API (FastAPI devuelve `422` automáticamente si algo no cuadra).
2. **Controlar** lo que sale de la API (`response_model`: por ejemplo, nunca devolver `password_hash`).
3. **Convertir** entre objetos Python y los `dict` que guarda `JsonDatabase` (ver [guia-base-datos-json.md](guia-base-datos-json.md)).

---

## 1. Dónde van los modelos

Cada servicio (módulo) tiene su carpeta con la misma estructura:

```text
services/
├── main.py
├── core/
│   ├── constants.py        # API_PREFIX = "/services/v1", ACTIVE_SERVICES
│   ├── database.py         # db
│   ├── repository.py       # Repository[M] genérico + nuevo_id()
│   ├── errors.py           # ApiError, NoEncontrado, Conflicto, validar()…
│   └── horario.py          # DiaSemana, FranjaHoraria, solapan()
└── auth/                   # un servicio = una carpeta (igual turnos, acceso_libre, inventario, puestos)
    ├── __init__.py
    ├── model.py            # ← lo que se guarda en JSON + enums
    ├── schemas.py          # ← DTOs de entrada (Create/Update) y salida (Publico)
    ├── repository.py       # dict ⇄ modelo, acceso a db
    ├── service.py          # reglas de negocio
    └── router.py           # endpoints FastAPI
```

> En el código, los modelos guardados van en `model.py` y los DTOs (`XCreate`, `XUpdate`, `XPublico`) en `schemas.py`. Las secciones siguientes los muestran juntos para explicar el patrón.

Solo `repository.py` habla con `db`. Los routers trabajan siempre con modelos, nunca con `dict` sueltos.

---

## 2. El patrón: una familia de modelos por entidad

Por cada entidad (Usuario, Turno, Material…) se crean varias clases que heredan unas de otras:

| Modelo | Para qué | Tiene `id` | Campos secretos |
|---|---|---|---|
| `XBase` | Campos comunes a todos | ✘ | ✘ |
| `XCreate` | Cuerpo del `POST` (lo que envía el cliente) | ✘ | Puede llevar `password` en claro |
| `XUpdate` | Cuerpo del `PATCH`: **todo opcional** | ✘ | ✘ |
| `XInDB` | Lo que se guarda en el JSON | ✔ | ✔ (`password_hash`) |
| `XPublic` | Lo que devuelve la API (`response_model`) | ✔ | ✘ |

Así nunca se mezclan los datos de entrada, los de almacenamiento y los de salida.

```text
          XBase
        ┌───┴────────┐
    XCreate        XPublic ── XInDB (+ secretos)
    XUpdate (independiente, todo Optional)
```

---

## 3. Piezas básicas de Pydantic v2

### 3.1 Tipos y restricciones con `Field`

```python
from datetime import datetime
from pydantic import BaseModel, Field

class MaterialBase(BaseModel):
    nombre: str = Field(min_length=2, max_length=80)
    categoria: str
    cantidad: int = Field(ge=0)                    # >= 0
    stock_minimo: int = Field(default=0, ge=0)
    ubicacion: str | None = None                   # opcional
    etiquetas: list[str] = Field(default_factory=list)   # ¡nunca `= []`!
```

### 3.2 Enumeraciones (`StrEnum`)

Usa `StrEnum` para valores cerrados. Se guardan en el JSON como texto y FastAPI los muestra como desplegable en `/docs`.

```python
from enum import StrEnum

class Rol(StrEnum):
    ADMIN = "ADMIN"
    PROFESOR = "PROFESOR"
    ALUMNO = "ALUMNO"

class EstadoPuesto(StrEnum):
    LIBRE = "libre"
    OCUPADO = "ocupado"
    RESERVADO = "reservado"
    AVERIADO = "averiado"
```

### 3.3 Validadores

- `@field_validator`: valida o transforma **un campo**.
- `@model_validator(mode="after")`: valida **varios campos a la vez**.

```python
from datetime import time
from pydantic import BaseModel, field_validator, model_validator

class TurnoBase(BaseModel):
    asignatura_id: str
    profesor_id: str
    grupo_id: str
    dia: DiaSemana
    hora_inicio: time
    hora_fin: time

    @field_validator("grupo_id")
    @classmethod
    def grupo_en_mayusculas(cls, v: str) -> str:
        return v.strip().upper()

    @model_validator(mode="after")
    def franja_valida(self):
        if self.hora_fin <= self.hora_inicio:
            raise ValueError("hora_fin debe ser posterior a hora_inicio")
        return self
```

Las reglas que necesitan **consultar la base de datos** no van en el modelo, sino en `service.py`: solapamiento de turnos, aforo, email único…

### 3.4 Configuración (`model_config`)

```python
from pydantic import BaseModel, ConfigDict

class UsuarioCreate(BaseModel):
    model_config = ConfigDict(
        str_strip_whitespace=True,   # quita espacios al principio y al final
        extra="forbid",              # 422 si envían campos que no existen (p. ej. "rol": "ADMIN")
    )
```

`extra="forbid"` es importante en los modelos de entrada: impide que un alumno se cuele un `"rol": "ADMIN"` en el registro.

---

## 4. Modelo ⇄ JsonDatabase

`JsonDatabase` guarda `dict` con `json.dump`, que **no sabe serializar** `datetime`, `date`, `time` ni `UUID`. Por eso, antes de guardar, conviértelos siempre con `mode="json"`:

| Operación | Código |
|---|---|
| Modelo → dict para **guardar** | `modelo.model_dump(mode="json")` |
| dict de la BD → modelo | `Modelo.model_validate(dato)` |
| `PATCH`: solo lo que envió el cliente | `cambios.model_dump(mode="json", exclude_unset=True)` |
| Modelo interno → modelo público | `Publico.model_validate(interno.model_dump())` |

```python
from core.database import db

COLECCION = "auth"

def crear(usuario: UsuarioInDB) -> UsuarioInDB:
    guardado = db.create(COLECCION, usuario.model_dump(mode="json"))
    return UsuarioInDB.model_validate(guardado)

def por_id(usuario_id: str) -> UsuarioInDB | None:
    dato = db.get_by_id(COLECCION, usuario_id)
    return UsuarioInDB.model_validate(dato) if dato else None

def actualizar(usuario_id: str, cambios: UsuarioUpdate) -> UsuarioInDB | None:
    dato = db.update(COLECCION, usuario_id, cambios.model_dump(mode="json", exclude_unset=True))
    return UsuarioInDB.model_validate(dato) if dato else None
```

> **`exclude_unset=True`** es la clave del `PATCH`: si el cliente solo envía `{"nombre": "Ana"}`, solo se actualiza `nombre`. Sin esa opción, los demás campos se sobrescribirían con `None`.

El `id` lo genera `db.create`. En el modelo, decláralo como `id: str` en `XInDB` / `XPublic`. No lo pongas en `XCreate`.

---

## 5. Ejemplo completo: `auth/models.py`

Sigue el diagrama de clases de [modulo-autenticacion.drawio](auth/modulo-autenticacion.drawio). Las tres subclases de usuario se distinguen por el campo `rol` mediante una **unión discriminada**: Pydantic elige la clase correcta al leer del JSON.

```python
from datetime import datetime
from enum import StrEnum
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, TypeAdapter, field_validator


# ------------------------------------------------------------------ #
# Enums
# ------------------------------------------------------------------ #
class Rol(StrEnum):
    ADMIN = "ADMIN"
    PROFESOR = "PROFESOR"
    ALUMNO = "ALUMNO"


class TipoAdministrador(StrEnum):
    TECNICO = "TECNICO"
    RESPONSABLE = "RESPONSABLE"


# ------------------------------------------------------------------ #
# Base común
# ------------------------------------------------------------------ #
class UsuarioBase(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    email: str = Field(max_length=120)       # o EmailStr: pip install "pydantic[email]"
    nombre: str = Field(min_length=1, max_length=60)
    apellidos: str = Field(min_length=1, max_length=120)

    @field_validator("email")
    @classmethod
    def email_normalizado(cls, v: str) -> str:
        v = v.lower()
        if "@" not in v:
            raise ValueError("email no válido")
        return v


# ------------------------------------------------------------------ #
# Lo que se guarda en auth.json (una clase por rol)
# ------------------------------------------------------------------ #
class UsuarioInDBBase(UsuarioBase):
    id: str
    password_hash: str
    activo: bool = True
    creado_en: datetime = Field(default_factory=datetime.now)
    ultimo_acceso: datetime | None = None


class AdministradorInDB(UsuarioInDBBase):
    rol: Literal[Rol.ADMIN] = Rol.ADMIN
    tipo: TipoAdministrador = TipoAdministrador.TECNICO


class ProfesorInDB(UsuarioInDBBase):
    rol: Literal[Rol.PROFESOR] = Rol.PROFESOR
    departamento: str | None = None
    asignaturas_ids: list[str] = Field(default_factory=list)


class AlumnoInDB(UsuarioInDBBase):
    rol: Literal[Rol.ALUMNO] = Rol.ALUMNO
    grupo_id: str
    curso: str | None = None


# Unión discriminada: según "rol" se construye la clase adecuada
UsuarioInDB = Annotated[
    AdministradorInDB | ProfesorInDB | AlumnoInDB,
    Field(discriminator="rol"),
]
usuario_adapter = TypeAdapter(UsuarioInDB)   # usuario_adapter.validate_python(dict)


# ------------------------------------------------------------------ #
# Entrada (requests)
# ------------------------------------------------------------------ #
class RegistroAlumnoRequest(UsuarioBase):
    model_config = ConfigDict(extra="forbid")   # nadie puede enviar "rol"
    password: str = Field(min_length=8, max_length=72)   # bcrypt usa como máximo 72 bytes
    grupo_id: str


class CrearUsuarioRequest(UsuarioBase):          # solo ADMIN
    model_config = ConfigDict(extra="forbid")
    rol: Rol
    password_temporal: str = Field(min_length=8, max_length=72)
    tipo: TipoAdministrador | None = None        # si rol == ADMIN
    departamento: str | None = None              # si rol == PROFESOR
    grupo_id: str | None = None                  # si rol == ALUMNO


class UsuarioUpdate(BaseModel):                  # PATCH: todo opcional
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    nombre: str | None = Field(default=None, min_length=1)
    apellidos: str | None = Field(default=None, min_length=1)


class CambioPasswordRequest(BaseModel):
    password_actual: str
    password_nueva: str = Field(min_length=8, max_length=72)


# ------------------------------------------------------------------ #
# Salida (responses) — sin password_hash
# ------------------------------------------------------------------ #
class UsuarioPublico(UsuarioBase):
    id: str
    rol: Rol
    activo: bool


class TokenResponse(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_in: int
    usuario: UsuarioPublico


class TokenPayload(BaseModel):
    sub: str
    rol: Rol
    scopes: list[str] = Field(default_factory=list)
    iat: int
    exp: int
    jti: str
```

### Cómo se usan

```python
# Leer de la BD → clase correcta según el rol
dato = db.get_by_id("auth", "...")
usuario = usuario_adapter.validate_python(dato)   # → ProfesorInDB, AlumnoInDB...
isinstance(usuario, ProfesorInDB)                 # True si rol == "PROFESOR"

# Pasar a la versión pública (descarta password_hash, departamento, etc.)
publico = UsuarioPublico.model_validate(usuario.model_dump())

# Guardar un alumno nuevo a partir del registro
alumno = AlumnoInDB(
    id="",                                         # db.create lo sustituye (ver nota)
    **req.model_dump(exclude={"password"}),
    password_hash=hasher.hash(req.password),
)
```

> **Nota sobre el `id`:** `db.create` solo genera un `id` cuando el campo no existe. Al guardar, excluye el `id` vacío: `db.create("auth", alumno.model_dump(mode="json", exclude={"id"}))`. Otra opción es generar el UUID en el propio modelo: `id: str = Field(default_factory=lambda: str(uuid4()))`.

---

## 6. Usar los modelos en el router

```python
from fastapi import APIRouter, status

router = APIRouter(prefix="/auth", tags=["auth"])   # main.py añade /services/v1

@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def registrar(req: RegistroAlumnoRequest):          # ← validación de entrada
    return auth_service.registrar_alumno(req)

@router.get("/me", response_model=UsuarioPublico)   # ← filtra la salida
def me(usuario = Depends(get_current_user)):
    return usuario                                   # aunque tenga password_hash, no sale
```

`response_model` **filtra** los campos: aunque devuelvas un `ProfesorInDB`, el cliente solo recibe los de `UsuarioPublico`.

---

## 7. Checklist para un servicio nuevo (ej. `turnos`)

1. Crear la carpeta `services/<modulo>/` con `__init__.py`, `model.py`, `schemas.py`, `repository.py`, `service.py` y `router.py`.
2. En `model.py`: enums y las entidades que se guardan, con `id: str = Field(default_factory=nuevo_id)`.
3. En `schemas.py`: `XCreate`, `XUpdate` (todo opcional) y, si hace falta, `XPublico`, con `extra="forbid"`.
4. En `repository.py`: `class XRepository(Repository[X])` con `COLECCION` y `MODELO`.
5. Añadir la colección a `ACTIVE_SERVICES` en `core/constants.py` (así el `lifespan` crea `data/<coleccion>.json`).
6. Incluir el router en `main.py`; el prefijo `/services/v1` se añade solo (`app.include_router(router, prefix=API_PREFIX)`).
7. Añadir los tests en `services/tests/test_<modulo>_api.py` y probarlo en `http://127.0.0.1:8000/docs`.

## 8. Errores típicos

| Error | Causa | Solución |
|---|---|---|
| `TypeError: Object of type datetime is not JSON serializable` | Guardar con `model_dump()` sin `mode="json"` | `model_dump(mode="json")` |
| El `PATCH` borra campos | Falta `exclude_unset=True` | `model_dump(exclude_unset=True)` |
| Todos los objetos comparten la misma lista | `campo: list = []` | `Field(default_factory=list)` |
| `ImportError: email-validator is not installed` | Usar `EmailStr` sin la dependencia | `pip install "pydantic[email]"` |
| La API devuelve `password_hash` | Falta `response_model` | `response_model=XPublic` |
| Un alumno se registra como ADMIN | El modelo de entrada acepta `rol` | No incluir `rol` + `extra="forbid"` |
| `.dict()` / `.parse_obj()` obsoletos | Sintaxis de Pydantic v1 | `.model_dump()` / `.model_validate()` |
