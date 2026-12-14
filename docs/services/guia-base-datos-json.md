# Guía rápida: base de datos JSON (`core/database.py`)

<div align="center">

[![Python](https://img.shields.io/badge/Python-JSON-3776AB?logo=python&logoColor=white)](../../services/core/database.py)
[![Persistencia](https://img.shields.io/badge/Almacenamiento-local-323330)](../../services/data)
[![Referencia](https://img.shields.io/badge/Nivel-técnico-6F42C1)](.)

</div>

[← Arquitectura](arquitectura.md) · [Guía de modelos](guia-modelos.md) · [Guía de uso](guia-uso.md)

> [!TIP]
> **Concepto clave:** cada colección se representa con una lista de documentos JSON identificada por `id`.

El backend (`services/`) guarda los datos en archivos JSON con la clase `JsonDatabase`. No necesita instalar ningún motor de base de datos.

## Cómo se guardan los datos

- Una **colección** equivale a un archivo: `services/data/<coleccion>.json`.
- Cada archivo contiene una **lista de documentos** (diccionarios).
- Cada documento tiene un campo `id`. Si no lo pasas, se genera un UUID automáticamente.
- La escritura es **atómica**: se escribe primero en un archivo temporal y luego se reemplaza el original. Además, un `RLock` evita que dos peticiones escriban a la vez.

```text
services/
├── core/
│   ├── constants.py      # DATA_DIR = services/data
│   └── database.py       # JsonDatabase + instancia global `db`
└── data/
    └── auth.json         # colección "auth" (usuarios)
```

Ejemplo de `data/auth.json`:

```json
[
  {
    "id": "3f2c1a9e-6b1d-4a43-9b8e-2f7a1c0d5e11",
    "email": "ana@alumnos.example",
    "nombre": "Ana",
    "rol": "ALUMNO",
    "activo": true
  }
]
```

## Importar la base de datos

Usa siempre la instancia global; no crees otra:

```python
from core.database import db
```

> Ejecuta el servidor desde la carpeta `services/` (`python main.py`). Si no, el import `core.database` falla.

## Inicializar colecciones al arrancar

Crea las colecciones en el `lifespan` de `main.py`. `init_collection` crea el archivo con `[]` si no existe; si ya existe, no lo toca.

```python
@asynccontextmanager
async def lifespan(app: FastAPI):
    db.init_collection("auth")
    # db.init_collection("turnos"), db.init_collection("inventario"), ...
    yield
```

## Operaciones (CRUD)

| Método | Devuelve | Descripción |
|---|---|---|
| `db.init_collection(col)` | `Path` | Crea el archivo de la colección si no existe |
| `db.create(col, data)` | `dict` | Inserta el documento y genera el `id` si falta. Lanza `ValueError` si el `id` ya existe |
| `db.get_all(col)` | `list[dict]` | Todos los documentos |
| `db.get_by_id(col, id)` | `dict \| None` | Un documento por su `id` |
| `db.find(col, where=None, **filtros)` | `list[dict]` | Filtra por igualdad de campos y/o con una función |
| `db.update(col, id, data)` | `dict \| None` | Actualización parcial (no permite cambiar el `id`) |
| `db.delete(col, id)` | `bool` | `True` si borró el documento |
| `db.clear(col)` | `None` | Vacía la colección |

### Ejemplos

```python
# Crear
usuario = db.create("auth", {"email": "ana@alumnos.example", "rol": "ALUMNO", "activo": True})
print(usuario["id"])  # UUID generado

# Leer
todos = db.get_all("auth")
uno = db.get_by_id("auth", usuario["id"])

# Buscar por campos (igualdad)
alumnos = db.find("auth", rol="ALUMNO", activo=True)

# Buscar con condición libre
con_email = db.find("auth", where=lambda u: u["email"].endswith("@alumnos.example"))

# El primero que cumpla (o None)
ana = next(iter(db.find("auth", email="ana@alumnos.example")), None)

# Actualizar (solo los campos indicados)
db.update("auth", usuario["id"], {"activo": False})

# Borrar
db.delete("auth", usuario["id"])
```

## Uso en un endpoint de FastAPI

Valida la entrada con Pydantic y convierte el modelo a `dict` con `model_dump()` antes de guardarlo:

```python
from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel
from core.database import db

router = APIRouter(prefix="/puestos", tags=["puestos"])

class PuestoIn(BaseModel):
    nombre: str
    estado: str = "libre"   # libre | ocupado | reservado | averiado

@router.post("", status_code=status.HTTP_201_CREATED)
def crear_puesto(puesto: PuestoIn):
    return db.create("puestos", puesto.model_dump())

@router.get("/{puesto_id}")
def obtener_puesto(puesto_id: str):
    puesto = db.get_by_id("puestos", puesto_id)
    if puesto is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Puesto no encontrado")
    return puesto
```

## Buenas prácticas y limitaciones

- **No devuelvas datos sensibles.** Por ejemplo, `password_hash` de la colección `auth`. Usa un modelo de salida (`UsuarioPublico`) como `response_model`.
- **Valores únicos**: la base de datos solo garantiza que el `id` sea único. Compruebas tú otras restricciones (email único, solapamientos de turnos, aforo) con `find` antes de `create` o `update`.
- **Rendimiento**: cada operación lee y escribe el archivo completo. Va bien para una práctica con cientos de registros, no para producción.
- **Relaciones**: no hay claves foráneas. Guarda el `id` de otro documento (`"profesor_id": "..."`) y resuélvelo con `get_by_id`.
- **Fechas**: JSON no tiene tipo fecha. Guárdalas como texto ISO 8601 (`datetime.now().isoformat()`).
- **Un solo proceso**: el bloqueo (`RLock`) protege los hilos de un mismo proceso. No arranques varios *workers* de uvicorn escribiendo en los mismos archivos.
- **Git**: añade `services/data/` al `.gitignore` si no quieres subir los datos de prueba.
