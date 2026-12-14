# <div align="center"><img src="LabElec/assets/icon.png" width="96" alt="LabElec" /><br />LabElec</div>

<div align="center">

**Sistema integral de gestión para laboratorios de electrónica**

Frontend multiplataforma con Expo y React Native · API REST con FastAPI · Persistencia local en JSON

[![CI/CD](https://github.com/rmmenendez05/LabElec/actions/workflows/ci.yml/badge.svg)](https://github.com/rmmenendez05/LabElec/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)](services/requirements.txt)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.168-009688?logo=fastapi&logoColor=white)](services/main.py)
[![Expo](https://img.shields.io/badge/Expo-SDK%2058-000020?logo=expo&logoColor=white)](LabElec/package.json)
[![TypeScript](https://img.shields.io/badge/TypeScript-6-3178C6?logo=typescript&logoColor=white)](LabElec/tsconfig.json)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](LabElec/LICENSE)

</div>

---

## Descripción

**LabElec** centraliza la operación diaria de un laboratorio de electrónica: turnos docentes, acceso libre, inventario, puestos de trabajo y gestión administrativa. La interfaz se adapta al rol autenticado y el backend aplica controles de acceso independientes en cada operación.

El proyecto está dividido en dos aplicaciones estrechamente relacionadas:

| Componente | Tecnología | Responsabilidad |
|---|---|---|
| [Frontend](LabElec/) | Expo, React Native, React 19 y TypeScript | Experiencia de usuario móvil y web |
| [Backend](services/) | FastAPI, Pydantic y Python | API, autorización y persistencia |

---

## Funcionalidades

<table>
<tr>
<td width="50%" valign="top">

### Gestión académica

- Calendario semanal de turnos
- Profesores asociados a asignaturas
- Asignación de puestos a grupos
- Creación, edición y borrado de turnos

</td>
<td width="50%" valign="top">

### Acceso libre

- Franjas disponibles por fecha
- Reserva de plaza o puesto concreto
- Consulta y cancelación de reservas
- Control de aforo y disponibilidad

</td>
</tr>
<tr>
<td width="50%" valign="top">

### Inventario

- Búsqueda y filtrado de material
- Préstamos y devoluciones
- Avisos de stock y asignaturas
- Reportes de defectos

</td>
<td width="50%" valign="top">

### Administración

- Gestión de usuarios y roles
- Activación y desactivación de cuentas
- Grupos y asignaturas
- Incidencias y partes de puestos

</td>
</tr>
</table>

---

## Cuentas de demostración

Ejecute el seeder desde la carpeta `services/`:

```powershell
cd services
python seed_demo.py
```

El seeder es idempotente: crea las cuentas que faltan y restablece sus contraseñas sin eliminar el resto de los datos.

| Rol | Acceso demostrable | Email | Contraseña |
|---|---|---|---|
| **Administrador** | Gestión completa y administración | `admin@labelec.es` | `LabElec123` |
| **Profesor** | Turnos propios, asignaturas y partes | `profesor@labelec.es` | `LabElec123` |
| **Alumno** | Turnos, reservas, préstamos e incidencias | `alumno@labelec.es` | `LabElec123` |

<details>
<summary><strong>Crear las cuentas al iniciar el backend</strong></summary>

Desde `services/`:

```powershell
$env:DEMO_DATA="1"
python main.py
```

El seeder se ejecutará durante el arranque y registrará las cuentas demo disponibles en la salida del servidor.

</details>

---

## Arquitectura

```text
Cliente Expo / React Native
            │
            ▼
   ApiClient y hooks de carga
            │
            ▼
      API REST FastAPI
            │
            ├── Autenticación y roles
            ├── Turnos
            ├── Acceso libre
            ├── Inventario
            └── Puestos
            │
            ▼
     Base JSON por colección
```

Las pantallas no contienen lógica de seguridad: muestran acciones según los permisos del usuario, mientras que el backend valida cada operación con permisos y, cuando corresponde, propiedad del recurso.

Documentación técnica:

- [Arquitectura del backend](docs/services/arquitectura.md)
- [Arquitectura del frontend](docs/frontend/frontend.md)
- [Guía de uso del backend](docs/services/guia-uso.md)

---

## Inicio rápido

### Requisitos

- Python 3.12
- Node.js 22
- npm

### 1. Iniciar el backend

Desde la raíz del proyecto:

```powershell
cd services

python -m venv .venv
.venv\Scripts\Activate.ps1

pip install -r requirements.txt

$env:JWT_SECRET="clave-larga-y-aleatoria-de-al-menos-32-caracteres"
python main.py
```

La API estará disponible en `http://127.0.0.1:8000`.

- Documentación interactiva: `http://127.0.0.1:8000/docs`
- Prefijo de la API: `/services/v1`

### 2. Iniciar el frontend

En otra terminal, desde la raíz del proyecto:

```powershell
cd LabElec

copy .env.example .env
npm ci
npx expo start
```

Configure `EXPO_PUBLIC_API_URL` según el entorno:

| Entorno | Ejemplo |
|---|---|
| Web o simulador iOS | `http://localhost:8000/services/v1` |
| Emulador Android | `http://10.0.2.2:8000/services/v1` |
| Dispositivo físico | `http://<IP-del-ordenador>:8000/services/v1` |

---

## Calidad y pruebas

### Backend

```powershell
cd services
.venv\Scripts\python.exe -m pytest
```

Actualmente, la suite incluye **135 pruebas** sobre API, reglas de negocio y persistencia.

### Frontend

```powershell
cd LabElec
npm test -- --runInBand
npm run typecheck
npm run lint
```

Actualmente, la suite incluye **52 pruebas** sobre autenticación, navegación y componentes.

---

## Integración continua

El workflow [`.github/workflows/ci.yml`](.github/workflows/ci.yml) se ejecuta automáticamente ante:

- `push`
- `pull_request`
- Ejecución manual desde GitHub Actions

La pipeline valida:

- Todas las pruebas del backend con pytest
- Todas las pruebas del frontend con Jest
- Tipado TypeScript
- Reglas de lint de Expo

---

## Seguridad y datos

- Las contraseñas se almacenan mediante bcrypt.
- Las sesiones usan JWT.
- Los datos locales permanecen fuera de Git gracias a `services/data/`.
- Los secretos y variables locales se excluyen mediante `.gitignore`.
- Los modelos de entrada rechazan campos desconocidos.
- Las respuestas públicas no exponen hashes de contraseña.

---

<div align="center">

**LabElec** · Gestión de laboratorio de electrónica

</div>
