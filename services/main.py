import logging
import os
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from core.constants import ACTIVE_SERVICES, API_PREFIX
from core.database import db
from core.errors import ApiError
from auth.repository import UsuarioRepository
from auth.router import auth_router, users_router
from auth.security import PasswordHasher
from auth.service import UsuarioService
from turnos.router import router as turnos_router
from acceso_libre.router import router as acceso_libre_router
from inventario.router import router as inventario_router
from puestos.router import router as puestos_router

log = logging.getLogger("labelec")


def crear_admin_inicial() -> None:
    """Crea el primer administrador desde ADMIN_EMAIL / ADMIN_PASSWORD si no hay ninguno activo."""
    email, password = os.getenv("ADMIN_EMAIL"), os.getenv("ADMIN_PASSWORD")
    if not email or not password:
        return
    service = UsuarioService(UsuarioRepository(db), PasswordHasher())
    if service.asegurar_admin_inicial(email, password):
        log.warning("Creado el administrador inicial %s", email)


@asynccontextmanager
async def lifespan(app: FastAPI):
    for coleccion in ACTIVE_SERVICES:
        db.init_collection(coleccion)
    crear_admin_inicial()
    if os.getenv("DEMO_DATA", "").strip().lower() in {"1", "true", "si", "sí", "yes"}:
        from seed_demo import crear_o_actualizar_cuentas_demo
        cuentas = crear_o_actualizar_cuentas_demo(db)
        log.warning("Cuentas demo disponibles: %s", ", ".join(c["email"] for c in cuentas))
    yield


app = FastAPI(
    title="LabElec Services",
    version="1.0.0",
    description="API del laboratorio de electrónica. Rutas: /services/v1/<modulo>.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(ApiError)
async def api_error_handler(_: Request, exc: ApiError) -> JSONResponse:
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.detalle}, headers=exc.headers)


for router in (auth_router, users_router, turnos_router, acceso_libre_router, inventario_router, puestos_router):
    app.include_router(router, prefix=API_PREFIX)


@app.get("/health", status_code=status.HTTP_200_OK, tags=["sistema"])
def check_health():
    return {"status": "ok"}


if __name__ == "__main__":
    uvicorn.run("main:app", reload=True)
