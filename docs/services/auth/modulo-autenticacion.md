# Módulo de autenticación y roles

<div align="center">

[![Modulo](https://img.shields.io/badge/Módulo-auth-E92063)](../../../services/auth)
[![Roles](https://img.shields.io/badge/Roles-ADMIN%20·%20PROFESOR%20·%20ALUMNO-6F42C1)](../../../services/auth/permisos.py)
[![Diagrama](https://img.shields.io/badge/Diagramas-draw.io-F08705)](modulo-autenticacion.drawio)

</div>

[← Arquitectura](../arquitectura.md) · [API](../../../services/auth/router.py) · [Diagrama](modulo-autenticacion.drawio)

> [!NOTE]
> **Responsabilidad:** identidad, sesiones JWT, registro público, gestión de usuarios y matriz de permisos.

Diseño del módulo de autenticación de LabElec, adaptado a la **Práctica 3: App de gestión para el Laboratorio de Electrónica** (`docs/requisitos/`).

Diagramas: [`modulo-autenticacion.drawio`](modulo-autenticacion.drawio). Ábrelo en draw.io (app de escritorio, extensión *Draw.io Integration* de VS Code o app.diagrams.net). Tiene cuatro páginas:

1. **Diagrama de clases**: backend (FastAPI) y frontend (Expo).
2. **Diagrama funcional**: casos de uso por rol, coloreados por requisito (R1–R4).
3. **Flujo de acceso**: arranque, login, registro y redirección por rol.
4. **Matriz de permisos**: qué puede hacer cada rol en cada requisito.

---

## 1. Roles

La práctica define tres roles. Cada uno se adapta así:

| Rol | Quién es | Cómo obtiene la cuenta | Qué hace principalmente |
|---|---|---|---|
| **Administrador** (`ADMIN`) | Técnico o responsable del laboratorio (`tipo`: `TECNICO` / `RESPONSABLE`) | El primer administrador lo crea el backend al arrancar; los siguientes, otro administrador | Gestiona usuarios, todos los turnos, franjas de acceso libre y aforo, inventario, préstamos, puestos y partes de incidente |
| **Profesor** (`PROFESOR`) | Docente que imparte asignaturas en el laboratorio | La crea un administrador (`POST /services/v1/auth/users`) con una contraseña temporal | Gestiona **sus** turnos, asigna puestos a sus turnos, indica el material de sus asignaturas, marca material defectuoso y abre partes |
| **Alumno** (`ALUMNO`) | Estudiante de un grupo | Se registra desde la app (`POST /services/v1/auth/register`). El rol se fuerza a `ALUMNO` | Consulta turnos y franjas libres, reserva y cancela **su** plaza o puesto, consulta el inventario y sus préstamos, y notifica incidencias |

Decisiones de diseño:

- **Solo el alumno se registra solo.** Así nadie puede darse a sí mismo permisos de profesor o administrador.
- **Las cuentas no se borran, se desactivan** (`activo = false`). Así se conservan las referencias de turnos, préstamos y partes. Un usuario desactivado no puede iniciar sesión.
- **Propiedad del recurso.** Para «sus turnos» o «sus reservas» no basta con el rol: el backend comprueba también que `profesor_id` / `alumno_id` coincide con el usuario del token.

## 2. Permisos por requisito

Resumen de la página 4 del diagrama (✔ = permitido, ✘ = no permitido):

| Requisito | Administrador | Profesor | Alumno |
|---|---|---|---|
| **R1 Turnos**: ver calendario semanal | ✔ | ✔ | ✔ |
| R1: crear, editar y eliminar turnos (sin solapamientos) | ✔ todos | ✔ solo los suyos | ✘ |
| **R2 Acceso libre**: ver franjas y plazas disponibles | ✔ | ✔ | ✔ |
| R2: configurar franjas y aforo máximo | ✔ | ✘ | ✘ |
| R2: reservar plaza o puesto (controla el aforo) | ✘ | ✘ | ✔ |
| R2: cancelar reservas | ✔ cualquiera | ✘ | ✔ solo las suyas |
| **R3 Inventario**: consultar con búsqueda y filtros | ✔ | ✔ | ✔ |
| R3: alta, baja y modificación de material | ✔ | ✘ | ✘ |
| R3: registrar préstamos y devoluciones | ✔ | ✘ | ✘ |
| R3: avisos de stock bajo | ✔ todos | ✔ de sus asignaturas | ✘ |
| R3: marcar componente defectuoso | ✔ | ✔ | Solo reportar |
| R3: indicar el material que necesita una asignatura | ✔ | ✔ sus asignaturas | ✘ |
| **R4 Puestos**: ver mapa y estado | ✔ | ✔ | ✔ |
| R4: alta y baja de puestos, cambio de estado | ✔ | ✘ | ✘ |
| R4: asignar puestos a turnos y reservas | ✔ | ✔ a sus turnos | Al reservar |
| R4: notificar una incidencia | ✔ | ✔ | ✔ |
| R4: abrir parte de incidente | ✔ | ✔ | ✘ |
| R4: gestionar y cerrar partes | ✔ | ✘ | ✘ |

En código, la tabla se implementa como un diccionario `PERMISOS_POR_ROL: dict[Rol, set[Permiso]]` dentro de `PoliticaAcceso`. Los endpoints la usan con `Depends(require_permiso(Permiso.X))`.

---

## 3. OAuth2 con JWT propio (repaso)

El backend actúa a la vez como **servidor de autorización** (emite tokens) y como **servidor de recursos** (los valida). No interviene ningún proveedor externo como Google o Microsoft. Se usa el flujo **OAuth2 *Resource Owner Password Credentials*** («password flow»), que es el que trae FastAPI de serie.

### 3.1 Piezas

| Pieza | Dónde | Para qué |
|---|---|---|
| `OAuth2PasswordRequestForm` | `fastapi.security` | Lee el formulario de login: `username`, `password`, `scope` y `grant_type=password` |
| `OAuth2PasswordBearer(tokenUrl="/services/v1/auth/token")` | `Dependencias` | Extrae el token de la cabecera `Authorization: Bearer <jwt>` y documenta el flujo en Swagger (botón *Authorize*) |
| `PasswordHasher` (bcrypt) | `auth/security.py` | Guarda solo el **hash** de la contraseña y la verifica en el login |
| `TokenService` (PyJWT, HS256) | `auth/security.py` | Firma y valida los JWT con una clave secreta propia (`JWT_SECRET`) |

### 3.2 Flujo

```text
App (Expo)                                   API (FastAPI)                        auth.json
   │ POST /services/v1/auth/token                  │                                   │
   │ Content-Type: application/x-www-form-urlencoded                                   │
   │ username=ana@...&password=****&grant_type=password                                │
   │──────────────────────────────────────────────▶│ por_email(username) ─────────────▶│
   │                                               │◀──────────────── usuario ─────────│
   │                                               │ bcrypt.verify(password, hash)     │
   │                                               │ ¿activo?                          │
   │                                               │ jwt.encode({sub, rol, scopes, exp})
   │◀── 200 {access_token, token_type:"bearer",    │                                   │
   │         expires_in, usuario}                  │                                   │
   │ SecureStore.guardar(token)                    │                                   │
   │                                               │                                   │
   │ GET /turnos   Authorization: Bearer <jwt>     │                                   │
   │──────────────────────────────────────────────▶│ OAuth2PasswordBearer → token      │
   │                                               │ jwt.decode (firma + exp)          │
   │                                               │ get_current_user → usuario activo │
   │                                               │ require_permiso(TURNOS_VER)       │
   │◀── 200 / 401 (token mal) / 403 (sin permiso)  │                                   │
```

### 3.3 Contenido del JWT

Un JWT tiene tres partes separadas por puntos: `header.payload.signature`, cada una en Base64URL. El payload **se puede leer sin la clave**, así que nunca debe llevar datos secretos:

```json
{
  "sub": "3f2c1a9e-6b1d-4a43-9b8e-2f7a1c0d5e11",
  "rol": "PROFESOR",
  "scopes": ["turnos:ver", "turnos:gestionar_propios", "puestos:asignar"],
  "iat": 1765700000,
  "exp": 1765703600,
  "jti": "b7c1..."
}
```

- `sub` (*subject*): id del usuario. `exp`: caducidad (60 min). `iat`: momento de emisión. `jti`: id único del token.
- `scopes`: los permisos del rol. Son los **scopes de OAuth2**; FastAPI los puede comprobar con `SecurityScopes`, como alternativa a `require_permiso`.
- La **firma** (HMAC-SHA256 con `JWT_SECRET`) impide modificar el payload; si alguien cambia `rol` a `ADMIN`, la firma deja de cuadrar y la API responde 401.

### 3.4 Códigos de respuesta

| Situación | Código |
|---|---|
| Usuario o contraseña incorrectos | `401` + `WWW-Authenticate: Bearer` |
| Cuenta desactivada | `403` |
| Sin token, token mal firmado o caducado | `401` + `WWW-Authenticate: Bearer` |
| Token válido pero sin permiso o sin ser propietario | `403` |
| Email ya registrado | `409` |
| Datos de entrada no válidos | `422` (Pydantic) |

### 3.5 Cosas a tener en cuenta

- **Logout con JWT *stateless*:** el servidor no guarda sesiones, así que cerrar sesión consiste en que la app borre el token. Si hiciera falta invalidar tokens antes de `exp`, se guardaría el `jti` en una lista negra (colección `tokens_revocados`).
- **Cambio de rol o desactivación:** `get_current_user` relee el usuario de la base de datos en cada petición. Así, un usuario desactivado pierde el acceso aunque su token siga vigente.
- **Secretos:** `JWT_SECRET` se lee de una variable de entorno, nunca del código. En el móvil, el token va en `expo-secure-store`, no en `AsyncStorage`, que no está cifrado.
- **Password flow:** la app es propia y de confianza, así que puede pedir la contraseña directamente. Si se integrara un proveedor externo (por ejemplo, el SSO de la universidad), se usaría *Authorization Code + PKCE*.

---

## 4. API del módulo

Todas las rutas siguen la convención `/services/v1/<modulo>` (ver [arquitectura.md](../arquitectura.md)). La gestión de usuarios forma parte del módulo `auth`, por eso cuelga de `/services/v1/auth/users`.

| Método | Ruta | Acceso | Descripción |
|---|---|---|---|
| `POST` | `/services/v1/auth/register` | Público | Registro de alumno. Devuelve `TokenResponse` (inicia sesión automáticamente) |
| `POST` | `/services/v1/auth/token` | Público | Login OAuth2 (formulario). Devuelve `TokenResponse` |
| `GET` | `/services/v1/auth/me` | Autenticado | Datos del usuario actual (`UsuarioPublico`) |
| `PATCH` | `/services/v1/auth/me` | Autenticado | Editar nombre y apellidos |
| `PATCH` | `/services/v1/auth/me/password` | Autenticado | Cambiar la contraseña (pide la actual) |
| `POST` | `/services/v1/auth/logout` | Autenticado | Revoca el `jti` del token (colección `tokens_revocados`) |
| `GET` | `/services/v1/auth/users?rol=&activo=` | ADMIN | Listar usuarios |
| `POST` | `/services/v1/auth/users` | ADMIN | Crear profesor o administrador |
| `GET` | `/services/v1/auth/users/{id}` | ADMIN | Ver usuario |
| `PATCH` | `/services/v1/auth/users/{id}` | ADMIN | Editar datos o rol |
| `PATCH` | `/services/v1/auth/users/{id}/estado` | ADMIN | Activar o desactivar |
| `POST` | `/services/v1/auth/users/{id}/reset-password` | ADMIN | Generar una contraseña temporal |

## 5. Persistencia

Colección `auth` de `JsonDatabase` (`services/data/auth.json`); se inicializa en el `lifespan` con `db.init_collection("auth")`. Consulta la [guía de la base de datos JSON](../guia-base-datos-json.md).

Documento guardado:

```json
{
  "id": "uuid",
  "email": "prof@example.com",
  "nombre": "Luis",
  "apellidos": "García",
  "password_hash": "$2b$12$...",
  "rol": "PROFESOR",
  "activo": true,
  "creado_en": "2026-12-14T10:00:00",
  "ultimo_acceso": null,
  "departamento": "Electrónica",
  "asignaturas_ids": ["asig-1", "asig-2"]
}
```

Los campos propios de cada rol (`tipo`; `departamento` y `asignaturas_ids`; `grupo_id` y `curso`) van en el mismo documento. `UsuarioRepository._a_modelo` construye `Administrador`, `Profesor` o `Alumno` según el valor de `rol`.

## 6. Frontend (Expo)

- **`AuthContext` + `AuthProvider`**: guardan `usuario`, `token` y `cargando` (con `useState` y `useContext`, como pide la práctica). Al arrancar, restauran la sesión con `useEffect` (token en SecureStore + `GET /services/v1/auth/me`).
- **`ApiClient`**: añade `Authorization: Bearer` a cada petición y hace `logout()` si recibe un 401.
- **Navegación por rol con Expo Router**: grupos `src/app/(auth)` (login y registro), `src/app/(admin)`, `src/app/(profesor)` y `src/app/(alumno)`, cada uno con su `_layout` que redirige si el rol no coincide.
- **Ocultar opciones en la interfaz es solo comodidad.** La seguridad real la aplica siempre el backend.

## 7. Dependencias necesarias

```bash
# Backend (services/)
pip install "pyjwt" "bcrypt" "python-multipart" "pydantic[email]"
# python-multipart es obligatorio para OAuth2PasswordRequestForm

# Frontend (LabElec/)
npx expo install expo-secure-store expo-router
```

## 8. Pendiente

- ~~Crear el primer administrador al arrancar~~: hecho. Si no hay ningún administrador activo, `main.py` lo crea a partir de `ADMIN_EMAIL` y `ADMIN_PASSWORD` (ver [guia-uso.md](../guia-uso.md#2-arrancar-el-backend)).
- Decidir si el registro de alumnos exige un dominio de email institucional.
