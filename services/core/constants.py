from pathlib import Path

# Ubicacion de los archivos
BASE_DIR = Path(__file__).parent.parent
DATA_DIR = BASE_DIR/ "data"

# Prefijo comun de la API: /services/v1/<modulo>
API_VERSION = "v1"
API_PREFIX = f"/services/{API_VERSION}"

# Colecciones de JsonDatabase que se crean al arrancar
ACTIVE_SERVICES = [
    "auth", "tokens_revocados",                       # auth
    "asignaturas", "grupos", "turnos",                # turnos (R1)
    "franjas_libres", "reservas",                     # acceso_libre (R2)
    "materiales", "prestamos", "reportes_defecto",    # inventario (R3)
    "puestos", "incidencias", "partes_incidente",     # puestos (R4)
]
