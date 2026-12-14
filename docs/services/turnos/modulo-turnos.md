# Módulo de turnos (R1)

<div align="center">

[![Modulo](https://img.shields.io/badge/Módulo-turnos-3178C6)](../../../services/turnos)
[![Requisito](https://img.shields.io/badge/R1-Turnos-2EA44F)](../../requisitos)
[![Diagrama](https://img.shields.io/badge/Diagramas-draw.io-F08705)](modulo-turnos.drawio)

</div>

[← Arquitectura](../arquitectura.md) · [API](../../../services/turnos/router.py) · [Diagrama](modulo-turnos.drawio)

> [!NOTE]
> **Responsabilidad:** turnos semanales, asignaturas, grupos, profesores y prevención de solapamientos.

Diseño del requisito **R1 · Turnos de profesores y asignaturas**:

- Crear, editar y eliminar turnos fijos: asignatura, profesor, grupo, día y franja horaria.
- Calendario o lista semanal con los turnos.
- Evitar solapamientos entre turnos.

Diagramas: [`modulo-turnos.drawio`](modulo-turnos.drawio). Tiene dos páginas:

1. **Diagrama de clases**.
2. **Flujo: crear o editar un turno**, con todas las comprobaciones en orden.

Paquete: `services/turnos/`. Ruta base: **`/services/v1/turnos`**.

---

## 1. Modelo

| Entidad | Colección | Campos principales |
|---|---|---|
| `Asignatura` | `asignaturas` | `id`, `codigo` (único), `nombre`, `curso`, `materiales_requeridos: list[MaterialRequerido]` |
| `Grupo` | `grupos` | `id`, `nombre`, `asignatura_id` |
| `Turno` | `turnos` | `id`, `asignatura_id`, `grupo_id`, `profesor_id`, `dia`, `hora_inicio`, `hora_fin`, `puestos_ids` |

- `dia` es un `DiaSemana` (`LUNES` … `VIERNES`). Las horas son `time` y se guardan como `"09:00:00"`.
- Un turno es **fijo**: se repite todas las semanas el mismo día y a la misma hora.
- `materiales_requeridos` lo gestiona el módulo de inventario (R3: «cada asignatura puede indicar los materiales que necesita»). Se guarda en la asignatura para no duplicar la entidad.
- `puestos_ids` son los puestos del laboratorio asignados al turno (R4: «asignación de puestos a turnos»).

## 2. Reglas de negocio

1. **Sin solapamientos.** El laboratorio es una única sala, así que dos turnos del mismo día no pueden coincidir en el tiempo, aunque sean de grupos distintos. Tampoco puede coincidir un turno con una franja de acceso libre. Dos franjas se solapan si `a.inicio < b.fin` y `b.inicio < a.fin`. Una que termina a las 10:00 y otra que empieza a las 10:00 **no** se solapan.
2. **Referencias válidas.** La asignatura y el grupo existen y el grupo es de esa asignatura (si no, `422`). El `profesor_id` es un usuario con rol `PROFESOR` y activo.
3. **Propiedad.** Un profesor solo crea, edita y elimina sus propios turnos (`profesor_id` = él), y solo de asignaturas que tenga en `asignaturas_ids`. El administrador gestiona todos.
4. **Al editar** se vuelven a aplicar todas las reglas sobre el turno ya modificado, sin contar el propio turno en la comprobación de solapes.
5. **Asignaturas y grupos** solo los gestiona el administrador. No se pueden borrar si hay turnos o grupos que los usan (`409`).
6. **Asignar puestos** (`PUT /{id}/puestos`): los puestos existen y están activos. Puede hacerlo el administrador, o el profesor si el turno es suyo.

## 3. Permisos

| Acción | Permiso | ADMIN | PROFESOR | ALUMNO |
|---|---|---|---|---|
| Ver turnos, calendario, asignaturas y grupos | `TURNOS_VER` | ✔ | ✔ | ✔ |
| Crear, editar y eliminar turnos | `TURNOS_GESTIONAR_TODOS` / `_PROPIOS` | ✔ todos | ✔ los suyos | ✘ |
| Gestionar asignaturas y grupos | `TURNOS_GESTIONAR_TODOS` | ✔ | ✘ | ✘ |
| Asignar puestos a un turno | `PUESTOS_ASIGNAR` | ✔ | ✔ sus turnos | ✘ |

## 4. API

| Método | Ruta | Descripción |
|---|---|---|
| `GET` | `/services/v1/turnos/asignaturas` | Listar asignaturas |
| `POST` | `/services/v1/turnos/asignaturas` | Crear asignatura (ADMIN) |
| `GET` · `PATCH` · `DELETE` | `/services/v1/turnos/asignaturas/{id}` | Ver, editar o borrar una asignatura |
| `GET` | `/services/v1/turnos/grupos?asignatura_id=` | Listar grupos |
| `POST` | `/services/v1/turnos/grupos` | Crear grupo (ADMIN) |
| `GET` · `PATCH` · `DELETE` | `/services/v1/turnos/grupos/{id}` | Ver, editar o borrar un grupo |
| `GET` | `/services/v1/turnos?dia=&profesor_id=&grupo_id=&asignatura_id=` | Lista de turnos ordenada por día y hora |
| `GET` | `/services/v1/turnos/semana?profesor_id=&grupo_id=` | Calendario semanal: `{ "LUNES": [TurnoDetalle…], … }` |
| `POST` | `/services/v1/turnos` | Crear turno |
| `GET` · `PATCH` · `DELETE` | `/services/v1/turnos/{id}` | Ver, editar (parcial) o eliminar un turno |
| `PUT` | `/services/v1/turnos/{id}/puestos` | Sustituir los puestos asignados: `{"puestos_ids": [...]}` |

`TurnoDetalle` añade al turno `asignatura_nombre`, `grupo_nombre` y `profesor_nombre`, para que la app pinte el calendario sin más peticiones.

### Ejemplo

```http
POST /services/v1/turnos
Authorization: Bearer <token de profesor>
Content-Type: application/json

{
  "asignatura_id": "a1",
  "grupo_id": "g1",
  "profesor_id": "<su id>",
  "dia": "LUNES",
  "hora_inicio": "09:00",
  "hora_fin": "11:00"
}
```

Si ya hay un turno el lunes de 10:00 a 12:00, responde `409` con `{"detail": "El turno se solapa con el turno de <asignatura> (LUNES 10:00-12:00)"}`.

## 5. Persistencia

```json
{
  "id": "5d0c…",
  "asignatura_id": "a1",
  "grupo_id": "g1",
  "profesor_id": "3f2c…",
  "dia": "LUNES",
  "hora_inicio": "09:00:00",
  "hora_fin": "11:00:00",
  "puestos_ids": ["p01", "p02"]
}
```
