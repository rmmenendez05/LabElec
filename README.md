# LabElec

LabElec es una aplicación móvil y web para gestionar un laboratorio de electrónica. El frontend está desarrollado con Expo y React Native; el backend es una API REST de FastAPI con persistencia en JSON.

## Qué permite hacer la aplicación

- **Turnos:** consultar el calendario semanal, crear turnos, editar o borrar turnos propios y asignar puestos.
- **Acceso libre:** consultar franjas disponibles, reservar una plaza o un puesto concreto y cancelar reservas.
- **Inventario:** buscar material, consultar stock, prestar y devolver unidades, registrar defectos y gestionar avisos.
- **Puestos:** ver el mapa del laboratorio, consultar el estado de cada puesto y gestionar incidencias y partes.
- **Usuarios y configuración:** administrar cuentas, asignaturas, grupos y franjas de acceso libre.

Las acciones visibles dependen del rol, pero los permisos reales se aplican también en el backend.

## Cuentas demo

Ejecuta desde `services/`:

```powershell
python seed_demo.py
```

El seeder es idempotente: crea las cuentas ausentes y restablece sus contraseñas sin borrar el resto de los datos.

| Caso | Email | Contraseña |
|---|---|---|
| Administrador | `admin@labelec.es` | `LabElec123` |
| Profesor | `profesor@labelec.es` | `LabElec123` |
| Alumno | `alumno@labelec.es` | `LabElec123` |

También se pueden generar automáticamente al arrancar el backend:

```powershell
$env:DEMO_DATA="1"
python main.py
```

Las cuentas demo representan:

- **Administrador:** acceso completo a gestión de usuarios, asignaturas, grupos, franjas, inventario y puestos.
- **Profesor:** consulta sus turnos y los turnos del laboratorio, gestiona sus turnos, asignaturas y partes propios.
- **Alumno:** consulta turnos y puestos disponibles, reserva plazas o puestos, gestiona sus préstamos y notifica incidencias.

## Arranque

### Backend

Desde `services/`:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
$env:JWT_SECRET="clave-larga-de-al-menos-32-caracteres"
python main.py
```

La API queda disponible en `http://127.0.0.1:8000`; su prefijo es `/services/v1`.

### Frontend

Desde `LabElec/`:

```powershell
copy .env.example .env
npm install
npx expo start
```

En móvil físico, sustituye `localhost` de `EXPO_PUBLIC_API_URL` por la IP del ordenador.

## Pruebas

Backend:

```powershell
cd services
.venv\Scripts\python.exe -m pytest
```

Frontend:

```powershell
cd LabElec
npm test -- --runInBand
npm run typecheck
```

## CI/CD

El workflow [`.github/workflows/ci.yml`](.github/workflows/ci.yml) se ejecuta en cada `push`, `pull_request` y ejecución manual.

Comprueba automáticamente:

- Las 135 pruebas del backend con pytest.
- Las 52 pruebas del frontend con Jest.
- Los tipos TypeScript con `tsc --noEmit`.
- Las reglas de lint de Expo.

Documentación detallada: [docs/frontend/frontend.md](docs/frontend/frontend.md) y [docs/services/arquitectura.md](docs/services/arquitectura.md).
