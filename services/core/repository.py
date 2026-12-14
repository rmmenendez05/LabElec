"""Repositorio genérico: CRUD de modelos Pydantic sobre una colección de JsonDatabase."""
from __future__ import annotations
from datetime import date, time
from enum import Enum
from uuid import uuid4
from typing import Any, Callable, ClassVar, Generic, TypeVar

from pydantic import BaseModel

from core.database import JsonDatabase

M = TypeVar("M", bound=BaseModel)


def _a_json(v: Any) -> Any:
    """Convierte un valor de filtro al formato con el que se guarda en el JSON."""
    if isinstance(v, Enum):
        return v.value
    if isinstance(v, (date, time)):  # datetime es subclase de date
        return v.isoformat()
    return v


class Repository(Generic[M]):
    """
    Subclases: fijan ``COLECCION`` y ``MODELO``.

        class TurnoRepository(Repository[Turno]):
            COLECCION = "turnos"
            MODELO = Turno

    El modelo debe tener un campo ``id: str``. Se guarda con ``model_dump(mode="json")``
    (fechas, horas y enums como texto) y se lee con ``model_validate``.
    """

    COLECCION: ClassVar[str]
    MODELO: ClassVar[type[BaseModel]]

    def __init__(self, db: JsonDatabase):
        self.db = db

    @property
    def lock(self):
        """Lock reentrante de la base de datos, para operaciones «comprobar y escribir»."""
        return self.db._lock

    # ------------------------------------------------------------------ #
    def crear(self, obj: M) -> M:
        return self._a_modelo(self.db.create(self.COLECCION, obj.model_dump(mode="json")))

    def por_id(self, obj_id: str) -> M | None:
        doc = self.db.get_by_id(self.COLECCION, str(obj_id))
        return self._a_modelo(doc) if doc else None

    def listar(self, where: Callable[[M], bool] | None = None, **filtros: Any) -> list[M]:
        """
        Filtros por igualdad sobre el JSON guardado (``None`` se ignora) y,
        opcionalmente, una condición sobre el modelo ya construido.
        """
        filtros = {k: _a_json(v) for k, v in filtros.items() if v is not None}
        modelos = [self._a_modelo(d) for d in self.db.find(self.COLECCION, **filtros)]
        return [m for m in modelos if where is None or where(m)]

    def actualizar(self, obj_id: str, cambios: dict[str, Any]) -> M | None:
        """
        Actualización parcial validada: fusiona los cambios con el documento actual,
        valida el resultado con el modelo y guarda. ``None`` si no existe.
        Lanza ``pydantic.ValidationError`` si el resultado no es válido.
        """
        with self.lock:
            actual = self.por_id(obj_id)
            if actual is None:
                return None
            cambios = {k: v for k, v in cambios.items() if k != "id"}
            nuevo = self.MODELO.model_validate({**actual.model_dump(), **cambios})
            guardado = self.db.update(self.COLECCION, str(obj_id), nuevo.model_dump(mode="json"))
            return self._a_modelo(guardado) if guardado else None

    def guardar(self, obj: M) -> M:
        """Sustituye el documento por el modelo completo (debe existir)."""
        guardado = self.db.update(self.COLECCION, str(obj.id), obj.model_dump(mode="json"))  # type: ignore[attr-defined]
        if guardado is None:
            raise KeyError(obj.id)  # type: ignore[attr-defined]
        return self._a_modelo(guardado)

    def eliminar(self, obj_id: str) -> bool:
        return self.db.delete(self.COLECCION, str(obj_id))

    # ------------------------------------------------------------------ #
    def _a_modelo(self, doc: dict[str, Any]) -> M:
        return self.MODELO.model_validate(doc)  # type: ignore[return-value]


def nuevo_id() -> str:
    """Id por defecto de los modelos: ``id: str = Field(default_factory=nuevo_id)``."""
    return str(uuid4())
