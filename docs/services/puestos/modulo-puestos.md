# Módulo de puestos (R4)

<div align="center">

[![Modulo](https://img.shields.io/badge/Módulo-puestos-3178C6)](../../../services/puestos)
[![Requisito](https://img.shields.io/badge/R4-Puestos-2EA44F)](../../requisitos)
[![Diagrama](https://img.shields.io/badge/Diagramas-draw.io-F08705)](modulo-puestos.drawio)

</div>

[← Arquitectura](../arquitectura.md) · [API](../../../services/puestos/router.py) · [Diagrama](modulo-puestos.drawio)

> [!NOTE]
> **Responsabilidad:** mapa de puestos, estados reales, incidencias, partes y reparación.

Diseño del requisito **R4 · Puestos de trabajo**:

- Mapa o lista de puestos con su estado: libre, ocupado, reservado o averiado.
- Asignación de puestos a turnos o reservas.
- Notificación de incidencias en un puesto.
- Apertura de partes de incidente para la reparación de equipos.

Diagramas: [`modulo-puestos.drawio`](modulo-puestos.drawio). Tiene dos páginas:

1. **Diagrama de clases**.
2. **Flujo: incidencia → parte → reparación**, y cómo se calcula el estado en el mapa.

Paquete: `services/puestos/`. Ruta base: **`/services/v1/puestos`**.

---

## 1. Modelo

| Entidad | Colección | Campos principales |
|---|---|---|
| `Puesto` | `puestos` | `id`, `codigo` (único, p. ej. `P01`), `nombre`, `fila`, `columna`, `equipos`, `estado`, `activo`, `observaciones` |
| `Incidencia` | `incidencias` | `id`, `puesto_id`, `autor_id`, `descripcion`, `estado`, `parte_id`, `creada_en` |
| `ParteIncidente` | `partes_incidente` | `id`, `puesto_id`, `titulo`, `descripcion`, `prioridad`, `estado`, `incidencias_ids`, `abierto_por`, `abierto_en`, `tecnico_id`, `puesto_inhabilitado`, `resolucion`, `cerrado_en` |

Enumeraciones:

- `EstadoPuesto`: `LIBRE`, `OCUPADO`, `RESERVADO`, `AVERIADO`. Sustituye al antiguo `CollegeSeatAssignment` de `turnos/models.py`.
- `EstadoIncidencia`: `NOTIFICADA`, `EN_PARTE`, `RESUELTA`, `DESCARTADA`.
- `EstadoParte`: `ABIERTO`, `EN_REPARACION`, `CERRADO`.
- `Prioridad`: `BAJA`, `MEDIA`, `ALTA`.

`fila` y `columna` sitúan el puesto en una cuadrícula, para que la app dibuje el mapa del laboratorio.

## 2. Estado del puesto: guardado y calculado

El campo `estado` guardado es el **estado base**, que cambia el administrador o un parte de incidente (normalmente `LIBRE` o `AVERIADO`). El **mapa** calcula el estado real en un momento dado (`GET /mapa?fecha=&hora=`, por defecto ahora). Se aplica la primera regla que se cumpla:

1. `AVERIADO` si el estado guardado es `AVERIADO`.
2. `OCUPADO` si hay un turno ese día de la semana, a esa hora, que tiene el puesto en `puestos_ids` (se devuelve `turno_id`).
3. `RESERVADO` si hay una reserva `ACTIVA` en esa fecha, en una franja que cubre esa hora, con ese `puesto_id` (se devuelve `reserva_id`).
4. Si no se cumple ninguna, el estado guardado.

Así el estado nunca se queda desfasado: no hay que «liberar» los puestos a mano cuando termina una clase.

## 3. Ciclo de una avería

1. Cualquier usuario **notifica una incidencia** en un puesto. Queda `NOTIFICADA`.
2. Un administrador o un profesor **abre un parte** del puesto. Puede agrupar varias incidencias de ese puesto, que pasan a `EN_PARTE`. Si `inhabilitar_puesto` es `true` (el valor por defecto), el puesto pasa a `AVERIADO`.
3. El administrador **gestiona el parte**: lo pasa a `EN_REPARACION`, asigna un técnico y cambia la prioridad.
4. El administrador **cierra el parte** con una `resolucion`. Sus incidencias pasan a `RESUELTA`. El puesto vuelve a `LIBRE` si no queda otro parte abierto que lo inhabilite.
5. Una incidencia que no requiere reparación la puede **descartar** el administrador (`DESCARTADA`).

Reglas:

- Las incidencias de un parte son del mismo puesto y están `NOTIFICADA` (`422`).
- No se puede editar ni cerrar un parte ya `CERRADO` (`409`).
- No se puede notificar una incidencia en un puesto dado de baja (`404`).
- El `codigo` del puesto es único (`409`).
- La baja de un puesto es lógica (`activo = false`). Un puesto dado de baja no sale en el mapa ni se puede asignar.

## 4. Asignación a turnos y reservas

La asignación vive en las entidades de los otros módulos. Este módulo solo la lee para el mapa:

- **Turnos:** `PUT /services/v1/turnos/{id}/puestos` (módulo de turnos).
- **Reservas:** al reservar (`puesto_id`) o después, por el administrador, con `PATCH /services/v1/acceso-libre/reservas/{id}/puesto`.

## 5. Permisos

| Acción | Permiso | ADMIN | PROFESOR | ALUMNO |
|---|---|---|---|---|
| Ver lista, mapa y estado | `PUESTOS_VER` | ✔ | ✔ | ✔ |
| Alta, baja, edición y cambio de estado | `PUESTOS_GESTIONAR` | ✔ | ✘ | ✘ |
| Notificar una incidencia | `INCIDENCIAS_NOTIFICAR` | ✔ | ✔ | ✔ |
| Ver incidencias | `INCIDENCIAS_NOTIFICAR` | ✔ todas | ✔ todas | ✔ las suyas |
| Abrir parte de incidente | `PARTES_ABRIR` | ✔ | ✔ | ✘ |
| Ver partes | `PARTES_ABRIR` | ✔ | ✔ | ✘ |
| Gestionar, cerrar partes y descartar incidencias | `PARTES_GESTIONAR` | ✔ | ✘ | ✘ |

## 6. API

| Método | Ruta | Descripción |
|---|---|---|
| `GET` | `/services/v1/puestos?estado=` | Lista de puestos ordenada por fila y columna |
| `GET` | `/services/v1/puestos/mapa?fecha=&hora=` | Puestos con su `estado_actual` en ese momento |
| `POST` | `/services/v1/puestos` | Alta de puesto (ADMIN) |
| `GET` · `PATCH` · `DELETE` | `/services/v1/puestos/{id}` | Ver, editar o dar de baja un puesto |
| `PATCH` | `/services/v1/puestos/{id}/estado` | Cambiar el estado guardado: `{"estado": "AVERIADO"}` (ADMIN) |
| `POST` | `/services/v1/puestos/incidencias` | Notificar: `{"puesto_id", "descripcion"}` |
| `GET` | `/services/v1/puestos/incidencias?estado=&puesto_id=` | Listar incidencias |
| `POST` | `/services/v1/puestos/incidencias/{id}/descartar` | Descartar una incidencia (ADMIN) |
| `POST` | `/services/v1/puestos/partes` | Abrir parte |
| `GET` | `/services/v1/puestos/partes?estado=&puesto_id=` | Listar partes |
| `GET` · `PATCH` | `/services/v1/puestos/partes/{id}` | Ver o gestionar un parte (estado, técnico, prioridad) |
| `POST` | `/services/v1/puestos/partes/{id}/cierre` | Cerrar parte: `{"resolucion"}` (ADMIN) |
