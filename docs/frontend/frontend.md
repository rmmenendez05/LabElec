# Frontend LabElec (React Native + Expo)

<div align="center">

[![React Native](https://img.shields.io/badge/React_Native-0.88-61DAFB?logo=react&logoColor=white)](../../LabElec/package.json)
[![Expo](https://img.shields.io/badge/Expo-SDK_58-000020?logo=expo&logoColor=white)](../../LabElec/app.json)
[![TypeScript](https://img.shields.io/badge/TypeScript-6-3178C6?logo=typescript&logoColor=white)](../../LabElec/tsconfig.json)

</div>

[← Índice](../../README.md) · [Arquitectura backend](../services/arquitectura.md) · [Diagrama](frontend.drawio)

> [!NOTE]
> **Referencia de interfaz:** estructura de rutas, navegación por roles, componentes reutilizables y estado de sesión.

Diseño de la app móvil de la **Práctica 3** (`docs/requisitos/`). Usa el backend de [`docs/services`](../services/arquitectura.md) a través de su API `/services/v1/<modulo>`.

Diagramas: [`frontend.drawio`](frontend.drawio). Tiene cuatro páginas:

1. **Capas y piezas**: rutas, componentes, hooks, contexto de sesión, clientes de la API y `ApiClient`.
2. **Navegación**: el árbol de `src/app` y qué ve cada rol.
3. **Flujo de sesión**: arranque, login, registro y token caducado.
4. **Pantallas por requisito**: qué pantalla cubre cada punto de R1–R4 y cada requisito técnico.

Para arrancar y configurar la app, consulta la sección [Inicio rápido](../../README.md#inicio-rápido).

---

## 1. Tecnología

| Pieza | Elección | Por qué |
|---|---|---|
| Base | Expo SDK 58, React Native 0.88, React 19, **TypeScript** | Proyecto creado con Expo. TypeScript detecta en compilación los errores de tipos contra la API |
| Navegación | **Expo Router** (`src/app`) | Rutas por archivos, `Stack`, `Tabs` y rutas dinámicas `[id]` |
| Estado global | **Context** (`AuthContext`) | Solo la sesión es global; el resto vive en cada pantalla |
| Datos | Hooks propios `useCarga` / `useAccion` sobre `fetch` | Sin dependencias extra; cubren cargar, recargar, errores y estado «enviando» |
| Token | `expo-secure-store` (nativo) / `localStorage` (web) | Cifrado en el móvil. SecureStore no existe en web |
| Estilos | `StyleSheet` + `src/theme` | Tema oscuro (fondo `#131313`) y un color por cada estado |
| Tests | Jest 30 + `jest-expo` + `@testing-library/react-native` | Herramientas recomendadas para SDK 58 |

## 2. Estructura

```text
LabElec/
├── app.json                 # scheme, plugin expo-router, tema oscuro
├── .env                     # EXPO_PUBLIC_API_URL=http://<ip>:8000/services/v1
├── src/
│   ├── app/                 # SOLO pantallas (cada archivo es una ruta)
│   │   ├── _layout.tsx      # AuthProvider + Stack.Protected
│   │   ├── (auth)/          # login, registro
│   │   └── (app)/
│   │       ├── (tabs)/      # index (turnos), acceso-libre, inventario, puestos, gestion, perfil
│   │       ├── turnos/      # nuevo, [id]
│   │       ├── acceso-libre/# reservas, franjas
│   │       ├── inventario/  # [id], nuevo, prestamos, avisos, reportes, asignaturas
│   │       ├── puestos/     # [id], incidencias, partes, parte/[id]
│   │       └── gestion/     # usuarios, usuario-nuevo, asignaturas
│   ├── api/                 # client.ts (ApiClient), types.ts y un archivo por módulo
│   ├── auth/                # AuthContext, permisos, tokenStorage
│   ├── hooks/               # useCarga, useAccion
│   ├── components/          # piezas de UI reutilizables
│   ├── theme/               # colores, espacios, colorEstado()
│   └── utils/               # fechas, horas, confirmar()
└── __tests__/               # tests (nunca dentro de src/app)
```

La regla es la misma que en el backend: **cada capa usa solo la de debajo**. Las pantallas no llaman a `fetch`: usan `src/api` a través de los hooks. `src/api` no sabe nada de React.

## 3. Sesión y seguridad

- **`AuthProvider`**: al arrancar lee el token de `tokenStorage` y pide `GET /auth/me`. Mientras tanto, la pantalla de carga (splash) sigue visible. Expone `usuario`, `token`, `cargando`, `login`, `registrar`, `logout`, `refrescarUsuario` y `puede(permiso)`.
- **`Stack.Protected`** (patrón recomendado por Expo Router): el grupo `(auth)` solo existe sin sesión y `(app)` solo con sesión. Al hacer login o logout, la navegación cambia sola, sin `router.replace` manual.
- **`ApiClient`**: añade `Authorization: Bearer` a cada petición. Ante **cualquier 401** llama a `onNoAutorizado`, que ejecuta `logout()`.
- **Errores**: toda respuesta no 2xx se convierte en `ApiError { status, detalle }`. Las pantallas muestran `detalle`, que es el `detail` del backend en español. Los `422` de Pydantic, que vienen como lista, se resumen en una línea.
- **Permisos en la UI**: `src/auth/permisos.ts` es una copia de `PoliticaAcceso.PERMISOS_POR_ROL` y solo sirve para **mostrar u ocultar** botones y pestañas. La seguridad real la aplica el backend: si la UI se equivoca, el backend responde 403 y la app muestra el mensaje.

> **Cambio respecto al diseño inicial de auth.** El diseño inicial proponía tres grupos de rutas, `(admin)`, `(profesor)` y `(alumno)`, cada uno con su `RoleGuard`. Se han unificado en **unas mismas pestañas para todos**, que muestran u ocultan acciones según `puede(permiso)`. Los tres roles comparten casi todas las pantallas (calendario, inventario, mapa), y con tres grupos habría que triplicarlas. La pestaña **Gestión** solo aparece para el administrador (`href: null` para el resto).

## 4. Pantallas

### Pestañas (`(app)/(tabs)`)

| Pestaña | Archivo | Contenido | Acciones según el rol |
|---|---|---|---|
| **Turnos** | `index.tsx` | Calendario semanal, una sección por día. Filtro «Todos / Mis turnos» para el profesor | PROFESOR y ADMIN: botón «Nuevo turno»; al tocar un turno se abre el detalle |
| **Acceso libre** | `acceso-libre.tsx` | Selector de fecha (próximos días laborables), franjas de ese día con plazas libres y puestos libres | ALUMNO: reservar una plaza o un puesto concreto. Enlaces a «Mis reservas» (ALUMNO) o a «Reservas» y «Franjas» (ADMIN) |
| **Inventario** | `inventario.tsx` | Buscador, chips de categoría y de estado, lista de material con unidades disponibles y estado | ADMIN: nuevo material, préstamos, reportes. PROFESOR y ADMIN: avisos de stock, material por asignatura |
| **Puestos** | `puestos.tsx` | **Mapa** en cuadrícula (fila y columna) con el color del estado real ahora o a la hora elegida. Leyenda | Todos: incidencias. PROFESOR y ADMIN: partes |
| **Gestión** | `gestion.tsx` | Solo ADMIN: accesos a usuarios, asignaturas y grupos, y franjas | — |
| **Perfil** | `perfil.tsx` | Datos de la cuenta, editar nombre, cambiar contraseña, cerrar sesión | — |

### Pantallas apiladas

| Ruta | Para qué | Quién |
|---|---|---|
| `turnos/nuevo` | Formulario: asignatura, grupo, profesor (solo ADMIN), día, hora de inicio y de fin | PROFESOR, ADMIN |
| `turnos/[id]` | Detalle; editar día y horas, borrar, asignar puestos (selección múltiple) | Todos ven; el dueño y el ADMIN editan |
| `acceso-libre/reservas` | Mis reservas (ALUMNO) o todas (ADMIN), con «Cancelar» | ALUMNO, ADMIN |
| `acceso-libre/franjas` | Lista de franjas; alta con día, horas y aforo; activar o desactivar y borrar | ADMIN |
| `inventario/[id]` | Detalle con unidades; marcar defectuoso, reportar, prestar, reparar, editar y dar de baja | Según el permiso |
| `inventario/nuevo` | Alta de material | ADMIN |
| `inventario/prestamos` | Préstamos activos e históricos; registrar devolución | ADMIN (todos); el resto, los suyos |
| `inventario/avisos` | Avisos de stock con su motivo | PROFESOR, ADMIN |
| `inventario/reportes` | Reportes de defectos; confirmar o descartar | PROFESOR ve; ADMIN resuelve |
| `inventario/asignaturas` | Material que necesita cada asignatura | PROFESOR (las suyas), ADMIN |
| `puestos/[id]` | Detalle; notificar incidencia, abrir parte, cambiar estado | Según el permiso |
| `puestos/incidencias` | Incidencias (las suyas si es ALUMNO); descartar | Todos |
| `puestos/partes` · `puestos/parte/[id]` | Lista y detalle de partes; pasar a reparación, asignar técnico, cerrar | PROFESOR ve; ADMIN gestiona |
| `gestion/usuarios` · `gestion/usuario-nuevo` | Lista con filtro por rol; activar o desactivar; reiniciar contraseña; alta de profesor o administrador | ADMIN |
| `gestion/asignaturas` | Asignaturas y sus grupos: alta y borrado | ADMIN |

## 5. Datos y estado

- **`useCarga(fn, deps)`** ejecuta una función de `src/api` y devuelve `{ datos, cargando, error, recargar }`. Vuelve a cargar al regresar a la pantalla (`useFocusEffect`), así los datos están al día después de editar en otra pantalla.
- **`useAccion(fn)`** sirve para crear, editar o borrar. Devuelve `{ ejecutar, enCurso, error }` y deshabilita el botón mientras la petición está en curso.
- Las listas usan **`FlatList`** (o `map` en listas cortas) con **`key` = `id` del backend**.
- No hay caché global: cada pantalla pide lo que muestra. Con los volúmenes de un laboratorio es suficiente, y evita datos desfasados entre roles.

## 6. Configuración

| Variable | Dónde | Ejemplo |
|---|---|---|
| `EXPO_PUBLIC_API_URL` | `LabElec/.env` | `http://192.168.1.50:8000/services/v1` |

Si no se define, se usa `http://localhost:8000/services/v1`, que solo funciona en web y en el emulador de iOS. En un móvil físico, usa la IP del ordenador y arranca el backend con `--host 0.0.0.0`. En el emulador de Android, usa `10.0.2.2`.

## 7. Tests

En `LabElec/__tests__/`, con Jest y Testing Library:

| Archivo | Qué comprueba |
|---|---|
| `permisos-test.ts` | La matriz de permisos coincide con la del backend |
| `api-client-test.ts` | Cabecera Bearer, JSON y formulario, `ApiError` con `detail` (texto y lista 422), 401 → `onNoAutorizado`, 204 sin cuerpo |
| `token-storage-test.ts` | SecureStore en nativo |
| `fechas-test.ts` | Próximos días laborables, día de la semana, horas `HH:MM` |
| `auth-context-test.tsx` | Restaurar la sesión, login, logout y token caducado |
| `login-test.tsx` | Validación del formulario, envío y mensaje de error |
| `componentes-test.tsx` | Mapa de puestos (colores por estado) y lista de material |
| `navegacion-test.tsx` | Sin sesión solo existe `/login`; con sesión se muestran las pestañas según el rol |
