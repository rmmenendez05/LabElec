# Módulo de inventario (R3)

<div align="center">

[![Modulo](https://img.shields.io/badge/Módulo-inventario-3178C6)](../../../services/inventario)
[![Requisito](https://img.shields.io/badge/R3-Inventario-2EA44F)](../../requisitos)
[![Diagrama](https://img.shields.io/badge/Diagramas-draw.io-F08705)](modulo-inventario.drawio)

</div>

[← Arquitectura](../arquitectura.md) · [API](../../../services/inventario/router.py) · [Diagrama](modulo-inventario.drawio)

> [!NOTE]
> **Responsabilidad:** materiales, existencias, préstamos, devoluciones, defectos y asignaturas.

Diseño del requisito **R3 · Inventario**:

- Listado de material: nombre, categoría, cantidad, estado y ubicación.
- Alta, baja y modificación de elementos, con búsqueda y filtros.
- Registro de préstamos y devoluciones, y aviso de stock bajo.
- Posibilidad de marcar componentes como defectuosos.
- Cada asignatura puede indicar los materiales de los que necesita stock.

Diagramas: [`modulo-inventario.drawio`](modulo-inventario.drawio). Tiene dos páginas:

1. **Diagrama de clases**.
2. **Flujo: préstamo y devolución**, y cómo se gestionan los defectos.

Paquete: `services/inventario/`. Ruta base: **`/services/v1/inventario`**.

---

## 1. Modelo

| Entidad | Colección | Campos principales |
|---|---|---|
| `Material` | `materiales` | `id`, `nombre`, `categoria`, `ubicacion`, `cantidad`, `defectuosos`, `prestados`, `stock_minimo`, `descripcion`, `activo` |
| `Prestamo` | `prestamos` | `id`, `material_id`, `usuario_id`, `cantidad`, `estado` (`ACTIVO` / `DEVUELTO`), `fecha_prestamo`, `fecha_devolucion_prevista`, `fecha_devolucion`, `registrado_por`, `observaciones` |
| `ReporteDefecto` | `reportes_defecto` | `id`, `material_id`, `autor_id`, `cantidad`, `descripcion`, `estado` (`PENDIENTE` / `CONFIRMADO` / `DESCARTADO`) |

### Unidades y estado de un material

`cantidad` son las unidades totales que tiene el laboratorio. De ellas:

```text
disponible = cantidad − defectuosos − prestados
```

El **estado** no se guarda, se calcula:

| Estado | Condición |
|---|---|
| `AGOTADO` | `disponible == 0` |
| `STOCK_BAJO` | `0 < disponible ≤ stock_minimo` |
| `DISPONIBLE` | `disponible > stock_minimo` |

Pydantic garantiza que `defectuosos + prestados ≤ cantidad`. Por eso no se puede bajar `cantidad` por debajo de lo que está prestado o averiado.

### Necesidades por asignatura

Se guardan en `Asignatura.materiales_requeridos` (módulo de turnos) como `[{"material_id": "m1", "cantidad": 10}]`. Este módulo es el que las lee y las modifica.

## 2. Reglas de negocio

1. **Préstamo.** Solo el administrador lo registra. El material está activo, el usuario existe y está activo, y `cantidad ≤ disponible` (`409 stock insuficiente`). Al registrarlo, `prestados += cantidad`.
2. **Devolución.** Solo se devuelven préstamos `ACTIVO` (`409` si ya está devuelto). Al devolver, `prestados −= cantidad`. Si se indica que vuelven `defectuosos` unidades, se suman a `defectuosos`.
3. **Defectos.**
   - El administrador y el profesor marcan unidades como defectuosas directamente: `defectuosos += n`, con `n ≤ disponible`.
   - El alumno solo puede **reportar**: crea un `ReporteDefecto` `PENDIENTE`. El administrador lo resuelve: si lo confirma, se marcan las unidades; si no, queda `DESCARTADO`.
   - Reparar (solo el administrador): `defectuosos −= n`.
4. **Baja.** Es lógica (`activo = false`): el material deja de salir en los listados, pero los préstamos antiguos siguen pudiendo consultarlo. No se puede dar de baja un material con préstamos activos (`409`).
5. **Avisos de stock.** `GET /avisos-stock` devuelve:
   - Los materiales en `STOCK_BAJO` o `AGOTADO`.
   - Los materiales cuya cantidad disponible es menor que la que necesita alguna asignatura (`INSUFICIENTE_PARA_ASIGNATURA`).

   El administrador ve todos los avisos. El profesor solo ve los de materiales que necesitan sus asignaturas.
6. **Necesidades de una asignatura.** Las fija el administrador, o el profesor si la asignatura está en sus `asignaturas_ids`. Los materiales tienen que existir y estar activos.
7. **Búsqueda.** `q` busca sin distinguir mayúsculas en nombre, categoría, ubicación y descripción. Los filtros `categoria`, `ubicacion` y `estado` se pueden combinar.

## 3. Permisos

| Acción | Permiso | ADMIN | PROFESOR | ALUMNO |
|---|---|---|---|---|
| Consultar material, búsqueda y filtros | `INVENTARIO_VER` | ✔ | ✔ | ✔ |
| Alta, baja, modificación y reparación | `INVENTARIO_GESTIONAR` | ✔ | ✘ | ✘ |
| Registrar préstamos y devoluciones | `PRESTAMOS_REGISTRAR` | ✔ | ✘ | ✘ |
| Ver préstamos | `PRESTAMOS_VER_PROPIOS` | ✔ todos | ✔ los suyos | ✔ los suyos |
| Ver avisos de stock bajo | `STOCK_AVISOS_VER` | ✔ todos | ✔ de sus asignaturas | ✘ |
| Marcar unidades defectuosas | `MATERIAL_MARCAR_DEFECTUOSO` | ✔ | ✔ | ✘ |
| Reportar un defecto | `MATERIAL_REPORTAR_DEFECTUOSO` | ✔ | ✔ | ✔ |
| Ver reportes de defectos | `MATERIAL_MARCAR_DEFECTUOSO` | ✔ | ✔ | ✘ |
| Resolver reportes | `INVENTARIO_GESTIONAR` | ✔ | ✘ | ✘ |
| Indicar el material de una asignatura | `ASIGNATURA_MATERIAL_INDICAR` | ✔ todas | ✔ las suyas | ✘ |

## 4. API

| Método | Ruta | Descripción |
|---|---|---|
| `GET` | `/services/v1/inventario/materiales?q=&categoria=&ubicacion=&estado=&incluir_bajas=` | Listado con búsqueda y filtros |
| `POST` | `/services/v1/inventario/materiales` | Alta de material (ADMIN) |
| `GET` · `PATCH` · `DELETE` | `/services/v1/inventario/materiales/{id}` | Ver, modificar o dar de baja un material |
| `GET` | `/services/v1/inventario/categorias` | Categorías existentes, para el filtro de la app |
| `POST` | `/services/v1/inventario/materiales/{id}/defectuosos` | Marcar unidades defectuosas: `{"cantidad", "descripcion"?}` |
| `POST` | `/services/v1/inventario/materiales/{id}/reparaciones` | Reparar unidades: `{"cantidad"}` (ADMIN) |
| `POST` | `/services/v1/inventario/materiales/{id}/reportes` | Reportar un defecto: `{"cantidad", "descripcion"}` |
| `GET` | `/services/v1/inventario/reportes?estado=` | Listar reportes |
| `POST` | `/services/v1/inventario/reportes/{id}/resolver` | `{"confirmar": true \| false}` (ADMIN) |
| `GET` | `/services/v1/inventario/prestamos?estado=&material_id=&usuario_id=` | Préstamos: todos (ADMIN) o los propios |
| `POST` | `/services/v1/inventario/prestamos` | Registrar préstamo (ADMIN) |
| `POST` | `/services/v1/inventario/prestamos/{id}/devolucion` | Registrar devolución: `{"defectuosos": 0}` (ADMIN) |
| `GET` | `/services/v1/inventario/avisos-stock` | Avisos de stock bajo |
| `GET` · `PUT` | `/services/v1/inventario/asignaturas/{id}/materiales` | Ver o sustituir el material que necesita una asignatura |

### Ejemplo de material en la respuesta

```json
{
  "id": "m1",
  "nombre": "Resistencia 1kΩ",
  "categoria": "Componentes pasivos",
  "ubicacion": "Armario A, cajón 3",
  "cantidad": 200,
  "defectuosos": 5,
  "prestados": 20,
  "stock_minimo": 50,
  "disponible": 175,
  "estado": "DISPONIBLE",
  "activo": true
}
```
