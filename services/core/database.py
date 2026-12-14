import json
import os
import tempfile
import threading
import uuid
from pathlib import Path
from typing import Any, Callable, Optional

try:
    from .constants import DATA_DIR
except ImportError:
    from constants import DATA_DIR


def initialize_data(src: Path) -> Path:
    """Crea el directorio de datos si no existe y lo devuelve."""
    src = Path(src)
    src.mkdir(parents=True, exist_ok=True)
    return src


class JsonDatabase:
    """
    Base de datos JSON mínima.

    Cada colección se guarda en un archivo ``<data_dir>/<coleccion>.json``
    con una lista de documentos (diccionarios). Cada documento tiene un
    campo ``id`` único que se genera automáticamente si no se proporciona.
    """

    ID_FIELD = "id"

    def __init__(self, data_dir: Path = DATA_DIR):
        self.data_dir = initialize_data(data_dir)
        self._lock = threading.RLock()

    # ------------------------------------------------------------------ #
    # Utilidades internas
    # ------------------------------------------------------------------ #
    def _path(self, collection: str) -> Path:
        return self.data_dir / f"{collection}.json"

    def _load(self, collection: str) -> list[dict]:
        path = self._path(collection)
        if not path.exists():
            return []
        with path.open("r", encoding="utf-8") as f:
            content = f.read().strip()
            return json.loads(content) if content else []

    def _save(self, collection: str, records: list[dict]) -> None:
        """Escritura atómica: escribe a un temporal y luego lo reemplaza."""
        path = self._path(collection)
        fd, tmp = tempfile.mkstemp(dir=self.data_dir, suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(records, f, ensure_ascii=False, indent=2)
            os.replace(tmp, path)
        except Exception:
            if os.path.exists(tmp):
                os.remove(tmp)
            raise

    # ------------------------------------------------------------------ #
    # CREATE
    # ------------------------------------------------------------------ #
    def create(self, collection: str, data: dict) -> dict:
        with self._lock:
            records = self._load(collection)
            record = dict(data)
            record.setdefault(self.ID_FIELD, str(uuid.uuid4()))
            if any(r.get(self.ID_FIELD) == record[self.ID_FIELD] for r in records):
                raise ValueError(f"Ya existe un registro con id '{record[self.ID_FIELD]}'")
            records.append(record)
            self._save(collection, records)
            return record

    # ------------------------------------------------------------------ #
    # READ
    # ------------------------------------------------------------------ #
    def get_all(self, collection: str) -> list[dict]:
        with self._lock:
            return self._load(collection)

    def get_by_id(self, collection: str, record_id: Any) -> Optional[dict]:
        with self._lock:
            return next(
                (r for r in self._load(collection) if r.get(self.ID_FIELD) == record_id),
                None,
            )

    def find(
        self,
        collection: str,
        where: Optional[Callable[[dict], bool]] = None,
        **filters: Any,
    ) -> list[dict]:
        """
        Busca registros por igualdad de campos (``find("users", role="admin")``)
        y/o por una función ``where`` (``find("users", where=lambda u: u["age"] > 18)``).
        """
        with self._lock:
            result = []
            for r in self._load(collection):
                if all(r.get(k) == v for k, v in filters.items()) and (where is None or where(r)):
                    result.append(r)
            return result

    # ------------------------------------------------------------------ #
    # UPDATE
    # ------------------------------------------------------------------ #
    def update(self, collection: str, record_id: Any, data: dict) -> Optional[dict]:
        """Actualización parcial. Devuelve el registro actualizado o None si no existe."""
        with self._lock:
            records = self._load(collection)
            for r in records:
                if r.get(self.ID_FIELD) == record_id:
                    r.update({k: v for k, v in data.items() if k != self.ID_FIELD})
                    self._save(collection, records)
                    return r
            return None

    # ------------------------------------------------------------------ #
    # DELETE
    # ------------------------------------------------------------------ #
    def delete(self, collection: str, record_id: Any) -> bool:
        """Elimina un registro. Devuelve True si se eliminó."""
        with self._lock:
            records = self._load(collection)
            remaining = [r for r in records if r.get(self.ID_FIELD) != record_id]
            if len(remaining) == len(records):
                return False
            self._save(collection, remaining)
            return True

    def clear(self, collection: str) -> None:
        """Vacía una colección completa."""
        with self._lock:
            self._save(collection, [])

    # ------------------------------------------------------------------ #
    # INIT
    # ------------------------------------------------------------------ #
    def init_collection(self, collection: str) -> Path:
        """Crea el archivo JSON de la colección (lista vacía) si no existe. Devuelve su ruta."""
        with self._lock:
            path = self._path(collection)
            if not path.exists():
                self._save(collection, [])
            return path


# Instancia global lista para importar: from core.database import db
db = JsonDatabase()
