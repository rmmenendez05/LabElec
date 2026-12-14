"""Genera las cuentas de demostración de LabElec.

Uso:
    python seed_demo.py

El seeder es idempotente: crea las cuentas que faltan y restablece las
contraseñas de las cuentas demo existentes sin borrar el resto de los datos.
"""

from datetime import datetime, timezone
from uuid import uuid4

from auth.model import AdminType, Administrador, Alumno, Profesor
from auth.repository import UsuarioRepository
from auth.security import PasswordHasher
from core.database import db
from core.constants import ACTIVE_SERVICES


DEMO_PASSWORD = "LabElec123"

CUENTAS_DEMO = (
    ("admin", "admin@labelec.es", "Ana", "Responsable", "ADMIN"),
    ("profesor", "profesor@labelec.es", "Pedro", "Docente", "PROFESOR"),
    ("alumno", "alumno@labelec.es", "Lucía", "Estudiante", "ALUMNO"),
)


def crear_o_actualizar_cuentas_demo(database=db) -> list[dict[str, str]]:
    for coleccion in ACTIVE_SERVICES:
        database.init_collection(coleccion)

    repo = UsuarioRepository(database)
    hasher = PasswordHasher()
    creadas: list[dict[str, str]] = []
    ahora = datetime.now(timezone.utc)

    for etiqueta, email, nombre, apellidos, rol in CUENTAS_DEMO:
        existente = repo.por_email(email)
        password_hash = hasher.hash(DEMO_PASSWORD)
        datos = {
            "email": email,
            "nombre": nombre,
            "apellidos": apellidos,
            "password_hash": password_hash,
            "activo": True,
        }

        if rol == "ADMIN":
            rol_datos = {**datos, "tipo": AdminType.RESPONSABLE}
            modelo = Administrador(
                id=existente.id if existente else uuid4(),
                rol="ADMIN",
                creado_en=existente.creado_en if existente else ahora,
                ultimo_acceso=existente.ultimo_acceso if existente else None,
                **rol_datos,
            )
        elif rol == "PROFESOR":
            rol_datos = {**datos, "departamento": "Electrónica", "asignaturas_ids": []}
            modelo = Profesor(
                id=existente.id if existente else uuid4(),
                rol="PROFESOR",
                creado_en=existente.creado_en if existente else ahora,
                ultimo_acceso=existente.ultimo_acceso if existente else None,
                **rol_datos,
            )
        else:
            rol_datos = {**datos, "grupo_id": "ELEC1-A", "curso": "2º"}
            modelo = Alumno(
                id=existente.id if existente else uuid4(),
                rol="ALUMNO",
                creado_en=existente.creado_en if existente else ahora,
                ultimo_acceso=existente.ultimo_acceso if existente else None,
                **rol_datos,
            )

        if existente:
            repo.actualizar(modelo.id, modelo.model_dump(exclude={"id", "creado_en"}))
        else:
            repo.crear(modelo)

        creadas.append({"rol": rol, "email": email, "password": DEMO_PASSWORD})

    return creadas


if __name__ == "__main__":
    cuentas = crear_o_actualizar_cuentas_demo()
    print("Cuentas demo disponibles:")
    for cuenta in cuentas:
        print(f"- {cuenta['rol']}: {cuenta['email']} / {cuenta['password']}")
