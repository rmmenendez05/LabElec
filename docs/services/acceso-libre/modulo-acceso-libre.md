# Módulo de acceso libre (R2)

<div align="center">

[![Modulo](https://img.shields.io/badge/Módulo-acceso_libre-3178C6)](../../../services/acceso_libre)
[![Requisito](https://img.shields.io/badge/R2-Acceso_libre-2EA44F)](../../requisitos)
[![Diagrama](https://img.shields.io/badge/Diagramas-draw.io-F08705)](modulo-acceso-libre.drawio)

</div>

[← Arquitectura](../arquitectura.md) · [API](../../../services/acceso_libre/router.py) · [Diagrama](modulo-acceso-libre.drawio)

> [!NOTE]
> **Responsabilidad:** franjas disponibles, aforo, reservas de plaza o puesto y cancelaciones.

Diseño del requisito **R2 · Turnos de acceso libre**:

- Mostrar las franjas en las que el laboratorio está disponible sin clase.
- Permitir al alumno reservar plaza o puesto y cancelar su reserva.
- Controlar el aforo máximo.

Diagramas: [`modulo-acceso-libre.drawio`](modulo-acceso-libre.drawio). Tiene dos páginas:

1. **Diagrama de clases**.
2. **Flujo: reservar plaza**, con todas las comprobaciones en orden.

Paquete: `services/acceso_libre/`. Ruta base: **`/services/v1/acceso-libre`**.

---

## 1. Modelo

| Entidad | Colección | Campos principales |
|---|---|---|
| `FranjaLibre` | `franjas_libres` | `id`, `dia`, `hora_inicio`, `hora_fin`, `aforo_maximo`, `activa`, `descripcion` |
| `Reserva` | `reservas` | `id`, `franja_id`, `fecha`, `alumno_id`, `puesto_id?`, `estado` (`ACTIVA` / `CANCELADA`), `creada_en`, `cancelada_en` |

- Una **franja** es semanal, como un turno: «los martes de 16:00 a 18:00, 20 plazas».
- Una **reserva** es para una **fecha concreta** de esa franja, por ejemplo el martes 15 de diciembre.
- La reserva puede ser **de plaza** (sin `puesto_id`) o **de puesto** (con `puesto_id`). Ambas cuentan para el aforo.

## 2. Reglas de negocio

1. **Disponible sin clase.** Una franja no puede solaparse con ningún turno (R1) ni con otra franja del mismo día (`409`). El módulo de turnos aplica la misma regla al revés.
2. **Aforo.** Las reservas `ACTIVA` de una franja y fecha no pueden superar `aforo_maximo` (`409 aforo completo`).
3. **Fecha válida.** Su día de la semana coincide con el de la franja y no es anterior a hoy (`422`).
4. **Una reserva por alumno**, franja y fecha (`409`).
5. **Puesto.** Si se pide un puesto, existe, está activo, no está `AVERIADO` y no lo tiene otra reserva activa en esa franja y fecha (`409`).
6. **Cancelar.** El alumno cancela solo las suyas y antes de que empiece la franja; el administrador puede cancelar cualquiera. La reserva pasa a `CANCELADA`, no se borra, y la plaza vuelve a quedar libre.
7. **Franjas.** No se puede bajar `aforo_maximo` por debajo de las reservas activas de una fecha futura. Tampoco se puede borrar una franja con reservas futuras activas (`409`); en ese caso se desactiva con `activa = false`. Una franja inactiva no admite reservas nuevas.

## 3. Permisos

| Acción | Permiso | ADMIN | PROFESOR | ALUMNO |
|---|---|---|---|---|
| Ver franjas y disponibilidad | `ACCESO_LIBRE_VER` | ✔ | ✔ | ✔ |
| Crear, editar y borrar franjas (aforo) | `ACCESO_LIBRE_CONFIGURAR` | ✔ | ✘ | ✘ |
| Reservar plaza o puesto | `RESERVAS_CREAR_PROPIAS` | ✘ | ✘ | ✔ para sí mismo |
| Ver reservas | `RESERVAS_CREAR_PROPIAS` / `RESERVAS_GESTIONAR_TODAS` | ✔ todas | ✘ | ✔ las suyas |
| Cancelar reservas | ídem | ✔ cualquiera | ✘ | ✔ las suyas |
| Asignar o cambiar el puesto de una reserva | `RESERVAS_GESTIONAR_TODAS` | ✔ | ✘ | Al reservar |

## 4. API

| Método | Ruta | Descripción |
|---|---|---|
| `GET` | `/services/v1/acceso-libre/franjas?dia=` | Listar franjas (por defecto solo activas; `incluir_inactivas=true` para todas) |
| `POST` | `/services/v1/acceso-libre/franjas` | Crear franja (ADMIN) |
| `GET` · `PATCH` · `DELETE` | `/services/v1/acceso-libre/franjas/{id}` | Ver, editar o borrar una franja |
| `GET` | `/services/v1/acceso-libre/disponibilidad?fecha=AAAA-MM-DD` | Franjas de ese día con plazas ocupadas y libres, y puestos libres |
| `GET` | `/services/v1/acceso-libre/reservas?fecha=&franja_id=&estado=` | El alumno ve las suyas; el administrador, todas |
| `POST` | `/services/v1/acceso-libre/reservas` | Reservar: `{"franja_id", "fecha", "puesto_id"?}` |
| `POST` | `/services/v1/acceso-libre/reservas/{id}/cancelar` | Cancelar una reserva |
| `PATCH` | `/services/v1/acceso-libre/reservas/{id}/puesto` | Asignar o quitar el puesto: `{"puesto_id": "p03" \| null}` (ADMIN) |

### Ejemplo de disponibilidad

```json
[
  {
    "franja": { "id": "f1", "dia": "MARTES", "hora_inicio": "16:00:00", "hora_fin": "18:00:00", "aforo_maximo": 20, "activa": true },
    "fecha": "2026-12-15",
    "aforo_maximo": 20,
    "plazas_ocupadas": 18,
    "plazas_libres": 2,
    "puestos_libres": ["p04", "p07"]
  }
]
```
