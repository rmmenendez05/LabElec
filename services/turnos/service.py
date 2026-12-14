from __future__ import annotations
from typing import Any

from core.database import JsonDatabase
from core.errors import Conflicto, DatosInvalidos, NoEncontrado, PermisoDenegado, validar
from core.horario import DiaSemana, FranjaHoraria
from auth.model import Profesor, Role, User
from auth.permisos import Permiso, PoliticaAcceso
from auth.repository import UsuarioRepository
from acceso_libre.repository import FranjaRepository
from puestos.repository import PuestoRepository
from turnos.model import Asignatura, Grupo, Turno
from turnos.repository import AsignaturaRepository, GrupoRepository, TurnoRepository
from turnos.schemas import (
    AsignaturaCreate,
    AsignaturaUpdate,
    CalendarioSemanal,
    GrupoCreate,
    GrupoUpdate,
    TurnoCreate,
    TurnoDetalle,
    TurnoUpdate,
)


# ====================================================================== #
# Asignaturas y grupos (solo ADMIN)
# ====================================================================== #
class AsignaturaService:
    def __init__(self, asignaturas: AsignaturaRepository, grupos: GrupoRepository, turnos: TurnoRepository):
        self.asignaturas = asignaturas
        self.grupos = grupos
        self.turnos = turnos

    @classmethod
    def desde_db(cls, db: JsonDatabase) -> AsignaturaService:
        return cls(AsignaturaRepository(db), GrupoRepository(db), TurnoRepository(db))

    # ---------------------------------------------------------- asignaturas
    def listar_asignaturas(self) -> list[Asignatura]:
        return sorted(self.asignaturas.listar(), key=lambda a: a.codigo)

    def obtener_asignatura(self, asignatura_id: str) -> Asignatura:
        asignatura = self.asignaturas.por_id(asignatura_id)
        if asignatura is None:
            raise NoEncontrado("Asignatura no encontrada")
        return asignatura

    def crear_asignatura(self, req: AsignaturaCreate) -> Asignatura:
        with self.asignaturas.lock:
            self._codigo_libre(req.codigo)
            return self.asignaturas.crear(Asignatura(**req.model_dump()))

    def actualizar_asignatura(self, asignatura_id: str, req: AsignaturaUpdate) -> Asignatura:
        with self.asignaturas.lock:
            self.obtener_asignatura(asignatura_id)
            cambios = req.model_dump(exclude_unset=True)
            if "codigo" in cambios:
                self._codigo_libre(cambios["codigo"], excluir_id=asignatura_id)
            return self.asignaturas.actualizar(asignatura_id, cambios)  # type: ignore[return-value]

    def eliminar_asignatura(self, asignatura_id: str) -> None:
        with self.asignaturas.lock:
            self.obtener_asignatura(asignatura_id)
            if self.grupos.listar(asignatura_id=asignatura_id) or self.turnos.listar(asignatura_id=asignatura_id):
                raise Conflicto("La asignatura tiene grupos o turnos: elimínalos antes")
            self.asignaturas.eliminar(asignatura_id)

    def _codigo_libre(self, codigo: str, excluir_id: str | None = None) -> None:
        otra = self.asignaturas.por_codigo(codigo)
        if otra is not None and otra.id != excluir_id:
            raise Conflicto(f"Ya existe una asignatura con el código '{codigo}'")

    # ---------------------------------------------------------------- grupos
    def listar_grupos(self, asignatura_id: str | None = None) -> list[Grupo]:
        return sorted(self.grupos.listar(asignatura_id=asignatura_id), key=lambda g: g.nombre)

    def obtener_grupo(self, grupo_id: str) -> Grupo:
        grupo = self.grupos.por_id(grupo_id)
        if grupo is None:
            raise NoEncontrado("Grupo no encontrado")
        return grupo

    def crear_grupo(self, req: GrupoCreate) -> Grupo:
        self.obtener_asignatura(req.asignatura_id)
        return self.grupos.crear(Grupo(**req.model_dump()))

    def actualizar_grupo(self, grupo_id: str, req: GrupoUpdate) -> Grupo:
        self.obtener_grupo(grupo_id)
        cambios = req.model_dump(exclude_unset=True)
        if cambios.get("asignatura_id"):
            self.obtener_asignatura(cambios["asignatura_id"])
            if self.turnos.listar(grupo_id=grupo_id):
                raise Conflicto("No se puede cambiar la asignatura de un grupo con turnos")
        return self.grupos.actualizar(grupo_id, cambios)  # type: ignore[return-value]

    def eliminar_grupo(self, grupo_id: str) -> None:
        self.obtener_grupo(grupo_id)
        if self.turnos.listar(grupo_id=grupo_id):
            raise Conflicto("El grupo tiene turnos: elimínalos antes")
        self.grupos.eliminar(grupo_id)


# ====================================================================== #
# Turnos
# ====================================================================== #
class TurnoService:
    def __init__(
        self,
        turnos: TurnoRepository,
        asignaturas: AsignaturaRepository,
        grupos: GrupoRepository,
        usuarios: UsuarioRepository,
        franjas: FranjaRepository,
        puestos: PuestoRepository,
    ):
        self.turnos = turnos
        self.asignaturas = asignaturas
        self.grupos = grupos
        self.usuarios = usuarios
        self.franjas = franjas
        self.puestos = puestos

    @classmethod
    def desde_db(cls, db: JsonDatabase) -> TurnoService:
        return cls(TurnoRepository(db), AsignaturaRepository(db), GrupoRepository(db),
                   UsuarioRepository(db), FranjaRepository(db), PuestoRepository(db))

    # --------------------------------------------------------------- lectura
    def listar(self, dia: DiaSemana | None = None, profesor_id: str | None = None,
               grupo_id: str | None = None, asignatura_id: str | None = None) -> list[TurnoDetalle]:
        turnos = self.turnos.listar(dia=dia, profesor_id=profesor_id, grupo_id=grupo_id, asignatura_id=asignatura_id)
        turnos.sort(key=lambda t: (t.dia.orden, t.hora_inicio))
        return self._detallar(turnos)

    def obtener(self, turno_id: str) -> TurnoDetalle:
        return self._detallar([self._turno(turno_id)])[0]

    def calendario(self, profesor_id: str | None = None, grupo_id: str | None = None) -> CalendarioSemanal:
        semana: CalendarioSemanal = {dia: [] for dia in DiaSemana}
        for t in self.listar(profesor_id=profesor_id, grupo_id=grupo_id):
            semana[t.dia].append(t)
        return semana

    # ------------------------------------------------------------- escritura
    def crear(self, req: TurnoCreate, actor: User) -> TurnoDetalle:
        datos = req.model_dump()
        if datos["profesor_id"] is None:
            if actor.rol != Role.PROFESOR:
                raise DatosInvalidos("profesor_id es obligatorio")
            datos["profesor_id"] = str(actor.id)
        turno = validar(Turno, datos)
        with self.turnos.lock:
            self._validar(turno, actor)
            return self._detallar([self.turnos.crear(turno)])[0]

    def actualizar(self, turno_id: str, req: TurnoUpdate, actor: User) -> TurnoDetalle:
        with self.turnos.lock:
            actual = self._turno(turno_id)
            self._comprobar_propiedad(actual, actor)
            nuevo = validar(Turno, {**actual.model_dump(), **req.model_dump(exclude_unset=True)})
            self._validar(nuevo, actor)
            return self._detallar([self.turnos.guardar(nuevo)])[0]

    def eliminar(self, turno_id: str, actor: User) -> None:
        with self.turnos.lock:
            turno = self._turno(turno_id)
            self._comprobar_propiedad(turno, actor)
            self.turnos.eliminar(turno_id)

    def asignar_puestos(self, turno_id: str, puestos_ids: list[str], actor: User) -> TurnoDetalle:
        with self.turnos.lock:
            turno = self._turno(turno_id)
            if not PoliticaAcceso.puede(actor, Permiso.PUESTOS_ASIGNAR):
                raise PermisoDenegado()
            if actor.rol != Role.ADMIN and not turno.es_de(str(actor.id)):
                raise PermisoDenegado("Solo puedes asignar puestos a tus turnos")
            ids = list(dict.fromkeys(puestos_ids))  # sin repetidos, conservando el orden
            self._comprobar_puestos(ids)
            turno.puestos_ids = ids
            return self._detallar([self.turnos.guardar(turno)])[0]

    # ---------------------------------------------------------------- reglas
    def _validar(self, turno: Turno, actor: User) -> None:
        asignatura = self.asignaturas.por_id(turno.asignatura_id)
        if asignatura is None:
            raise NoEncontrado("Asignatura no encontrada")
        grupo = self.grupos.por_id(turno.grupo_id)
        if grupo is None:
            raise NoEncontrado("Grupo no encontrado")
        if grupo.asignatura_id != asignatura.id:
            raise DatosInvalidos("El grupo no pertenece a esa asignatura")

        profesor = self.usuarios.por_id(turno.profesor_id)
        if not isinstance(profesor, Profesor) or not profesor.activo:
            raise DatosInvalidos("profesor_id no corresponde a un profesor activo")

        if not PoliticaAcceso.tiene_alcance_total(actor, Permiso.TURNOS_GESTIONAR_PROPIOS):
            if not turno.es_de(str(actor.id)):
                raise PermisoDenegado("Solo puedes gestionar tus propios turnos")
            if not profesor.imparte(asignatura.id):
                raise PermisoDenegado("No impartes esa asignatura")

        self._comprobar_puestos(turno.puestos_ids)
        self._comprobar_solapes(turno, excluir_id=turno.id)

    def _comprobar_solapes(self, franja: FranjaHoraria, excluir_id: str | None = None) -> None:
        for otro in self.turnos.del_dia(franja.dia):
            if otro.id != excluir_id and franja.solapa_con(otro):
                asig = self.asignaturas.por_id(otro.asignatura_id)
                nombre = asig.nombre if asig else otro.asignatura_id
                raise Conflicto(f"El turno se solapa con el turno de {nombre} ({otro.texto()})")
        for libre in self.franjas.activas_del_dia(franja.dia):
            if franja.solapa_con(libre):
                raise Conflicto(f"El turno se solapa con una franja de acceso libre ({libre.texto()})")

    def _comprobar_propiedad(self, turno: Turno, actor: User) -> None:
        if not PoliticaAcceso.puede(actor, Permiso.TURNOS_GESTIONAR_PROPIOS, turno.model_dump()):
            raise PermisoDenegado("Solo puedes gestionar tus propios turnos")

    def _comprobar_puestos(self, puestos_ids: list[str]) -> None:
        for pid in puestos_ids:
            puesto = self.puestos.por_id(pid)
            if puesto is None or not puesto.activo:
                raise NoEncontrado(f"Puesto '{pid}' no encontrado")

    # ------------------------------------------------------------- auxiliares
    def _turno(self, turno_id: str) -> Turno:
        turno = self.turnos.por_id(turno_id)
        if turno is None:
            raise NoEncontrado("Turno no encontrado")
        return turno

    def _detallar(self, turnos: list[Turno]) -> list[TurnoDetalle]:
        cache: dict[tuple[str, str], Any] = {}

        def nombre(tipo: str, obj_id: str) -> str | None:
            if (tipo, obj_id) not in cache:
                if tipo == "asig":
                    o = self.asignaturas.por_id(obj_id)
                    cache[(tipo, obj_id)] = o.nombre if o else None
                elif tipo == "grupo":
                    o = self.grupos.por_id(obj_id)
                    cache[(tipo, obj_id)] = o.nombre if o else None
                else:
                    o = self.usuarios.por_id(obj_id)
                    cache[(tipo, obj_id)] = o.nombre_completo() if o else None
            return cache[(tipo, obj_id)]

        return [
            TurnoDetalle(
                **t.model_dump(),
                asignatura_nombre=nombre("asig", t.asignatura_id),
                grupo_nombre=nombre("grupo", t.grupo_id),
                profesor_nombre=nombre("prof", t.profesor_id),
            )
            for t in turnos
        ]
