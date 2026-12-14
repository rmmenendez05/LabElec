from __future__ import annotations
from datetime import date, datetime, time
from typing import Callable

from core.database import JsonDatabase
from core.errors import Conflicto, DatosInvalidos, NoEncontrado, PermisoDenegado, validar
from core.horario import DiaSemana
from auth.model import Role, User
from auth.permisos import Permiso, PoliticaAcceso
from auth.repository import UsuarioRepository
from acceso_libre.repository import FranjaRepository, ReservaRepository
from puestos.model import (
    EstadoIncidencia,
    EstadoParte,
    EstadoPuesto,
    Incidencia,
    ParteIncidente,
    Puesto,
)
from puestos.repository import IncidenciaRepository, ParteRepository, PuestoRepository
from puestos.schemas import (
    CerrarParteRequest,
    IncidenciaCreate,
    ParteCreate,
    ParteUpdate,
    PuestoCreate,
    PuestoEnMapa,
    PuestoUpdate,
)
from turnos.repository import TurnoRepository

Reloj = Callable[[], datetime]


def _puesto(repo: PuestoRepository, puesto_id: str, solo_activo: bool = True) -> Puesto:
    puesto = repo.por_id(puesto_id)
    if puesto is None or (solo_activo and not puesto.activo):
        raise NoEncontrado("Puesto no encontrado")
    return puesto


# ====================================================================== #
# Puestos y mapa
# ====================================================================== #
class PuestoService:
    def __init__(self, puestos: PuestoRepository, turnos: TurnoRepository, franjas: FranjaRepository,
                 reservas: ReservaRepository, ahora: Reloj = datetime.now):
        self.puestos = puestos
        self.turnos = turnos
        self.franjas = franjas
        self.reservas = reservas
        self.ahora = ahora

    @classmethod
    def desde_db(cls, db: JsonDatabase) -> PuestoService:
        return cls(PuestoRepository(db), TurnoRepository(db), FranjaRepository(db), ReservaRepository(db))

    def listar(self, estado: EstadoPuesto | None = None, incluir_bajas: bool = False) -> list[Puesto]:
        puestos = self.puestos.listar(estado=estado, activo=None if incluir_bajas else True)
        return sorted(puestos, key=lambda p: (p.fila, p.columna, p.codigo))

    def obtener(self, puesto_id: str) -> Puesto:
        return _puesto(self.puestos, puesto_id, solo_activo=False)

    def crear(self, req: PuestoCreate) -> Puesto:
        puesto = Puesto(**req.model_dump(), estado=EstadoPuesto.LIBRE)
        puesto.codigo = puesto.codigo.upper()
        with self.puestos.lock:
            self._comprobar_unicos(puesto)
            return self.puestos.crear(puesto)

    def actualizar(self, puesto_id: str, req: PuestoUpdate) -> Puesto:
        with self.puestos.lock:
            actual = _puesto(self.puestos, puesto_id)
            nuevo = validar(Puesto, {**actual.model_dump(), **req.model_dump(exclude_unset=True)})
            nuevo.codigo = nuevo.codigo.upper()
            self._comprobar_unicos(nuevo)
            return self.puestos.guardar(nuevo)

    def dar_de_baja(self, puesto_id: str) -> None:
        with self.puestos.lock:
            puesto = _puesto(self.puestos, puesto_id)
            puesto.activo = False
            self.puestos.guardar(puesto)

    def cambiar_estado(self, puesto_id: str, estado: EstadoPuesto) -> Puesto:
        with self.puestos.lock:
            puesto = _puesto(self.puestos, puesto_id)
            puesto.estado = estado
            return self.puestos.guardar(puesto)

    def mapa(self, fecha: date | None = None, hora: time | None = None) -> list[PuestoEnMapa]:
        """Estado real de cada puesto en ``fecha`` y ``hora`` (por defecto, ahora)."""
        ahora = self.ahora()
        fecha = fecha or ahora.date()
        hora = hora or ahora.time()
        dia = DiaSemana.de_fecha(fecha)

        ocupado_por: dict[str, str] = {}
        reservado_por: dict[str, str] = {}
        if dia is not None:
            for turno in self.turnos.del_dia(dia):
                if turno.cubre(hora):
                    for pid in turno.puestos_ids:
                        ocupado_por.setdefault(pid, turno.id)
            franjas_ahora = {f.id for f in self.franjas.activas_del_dia(dia) if f.cubre(hora)}
            for reserva in self.reservas.activas_en_fecha(fecha):
                if reserva.puesto_id and reserva.franja_id in franjas_ahora:
                    reservado_por.setdefault(reserva.puesto_id, reserva.id)

        resultado = []
        for p in self.listar():
            if p.estado == EstadoPuesto.AVERIADO:
                resultado.append(PuestoEnMapa(puesto=p, estado_actual=EstadoPuesto.AVERIADO))
            elif p.id in ocupado_por:
                resultado.append(PuestoEnMapa(puesto=p, estado_actual=EstadoPuesto.OCUPADO, turno_id=ocupado_por[p.id]))
            elif p.id in reservado_por:
                resultado.append(PuestoEnMapa(puesto=p, estado_actual=EstadoPuesto.RESERVADO,
                                              reserva_id=reservado_por[p.id]))
            else:
                resultado.append(PuestoEnMapa(puesto=p, estado_actual=p.estado))
        return resultado

    def _comprobar_unicos(self, puesto: Puesto) -> None:
        otro = self.puestos.por_codigo(puesto.codigo)
        if otro is not None and otro.id != puesto.id:
            raise Conflicto(f"Ya existe un puesto con el código '{puesto.codigo}'")
        for p in self.puestos.listar(activo=True):
            if p.id != puesto.id and (p.fila, p.columna) == (puesto.fila, puesto.columna):
                raise Conflicto(f"La posición ({puesto.fila}, {puesto.columna}) ya la ocupa el puesto {p.codigo}")


# ====================================================================== #
# Incidencias
# ====================================================================== #
class IncidenciaService:
    def __init__(self, incidencias: IncidenciaRepository, puestos: PuestoRepository, ahora: Reloj = datetime.now):
        self.incidencias = incidencias
        self.puestos = puestos
        self.ahora = ahora

    @classmethod
    def desde_db(cls, db: JsonDatabase) -> IncidenciaService:
        return cls(IncidenciaRepository(db), PuestoRepository(db))

    def notificar(self, req: IncidenciaCreate, actor: User) -> Incidencia:
        _puesto(self.puestos, req.puesto_id)
        return self.incidencias.crear(Incidencia(
            puesto_id=req.puesto_id, autor_id=str(actor.id), descripcion=req.descripcion, creada_en=self.ahora(),
        ))

    def listar(self, actor: User, estado: EstadoIncidencia | None = None,
               puesto_id: str | None = None) -> list[Incidencia]:
        autor_id = None if self._ve_todas(actor) else str(actor.id)
        incidencias = self.incidencias.listar(estado=estado, puesto_id=puesto_id, autor_id=autor_id)
        return sorted(incidencias, key=lambda i: i.creada_en, reverse=True)

    def obtener(self, incidencia_id: str, actor: User) -> Incidencia:
        incidencia = self._incidencia(incidencia_id)
        if not self._ve_todas(actor) and not incidencia.es_de(str(actor.id)):
            raise PermisoDenegado("Solo puedes ver tus incidencias")
        return incidencia

    def descartar(self, incidencia_id: str) -> Incidencia:
        with self.incidencias.lock:
            incidencia = self._incidencia(incidencia_id)
            if incidencia.estado != EstadoIncidencia.NOTIFICADA:
                raise Conflicto("Solo se pueden descartar incidencias NOTIFICADAS")
            incidencia.estado = EstadoIncidencia.DESCARTADA
            return self.incidencias.guardar(incidencia)

    def _incidencia(self, incidencia_id: str) -> Incidencia:
        incidencia = self.incidencias.por_id(incidencia_id)
        if incidencia is None:
            raise NoEncontrado("Incidencia no encontrada")
        return incidencia

    @staticmethod
    def _ve_todas(actor: User) -> bool:
        return PoliticaAcceso.tiene_permiso(actor.rol, Permiso.PARTES_ABRIR)


# ====================================================================== #
# Partes de incidente
# ====================================================================== #
class ParteService:
    def __init__(self, partes: ParteRepository, incidencias: IncidenciaRepository, puestos: PuestoRepository,
                 usuarios: UsuarioRepository, ahora: Reloj = datetime.now):
        self.partes = partes
        self.incidencias = incidencias
        self.puestos = puestos
        self.usuarios = usuarios
        self.ahora = ahora

    @classmethod
    def desde_db(cls, db: JsonDatabase) -> ParteService:
        return cls(ParteRepository(db), IncidenciaRepository(db), PuestoRepository(db), UsuarioRepository(db))

    def listar(self, estado: EstadoParte | None = None, puesto_id: str | None = None) -> list[ParteIncidente]:
        return sorted(self.partes.listar(estado=estado, puesto_id=puesto_id), key=lambda p: p.abierto_en, reverse=True)

    def obtener(self, parte_id: str) -> ParteIncidente:
        parte = self.partes.por_id(parte_id)
        if parte is None:
            raise NoEncontrado("Parte no encontrado")
        return parte

    def abrir(self, req: ParteCreate, actor: User) -> ParteIncidente:
        with self.partes.lock:
            puesto = _puesto(self.puestos, req.puesto_id)
            incidencias = []
            for iid in dict.fromkeys(req.incidencias_ids):
                inc = self.incidencias.por_id(iid)
                if inc is None:
                    raise NoEncontrado(f"Incidencia '{iid}' no encontrada")
                if inc.puesto_id != puesto.id:
                    raise DatosInvalidos(f"La incidencia '{iid}' es de otro puesto")
                if inc.estado != EstadoIncidencia.NOTIFICADA:
                    raise DatosInvalidos(f"La incidencia '{iid}' no está NOTIFICADA")
                incidencias.append(inc)

            parte = self.partes.crear(ParteIncidente(
                puesto_id=puesto.id, titulo=req.titulo, descripcion=req.descripcion, prioridad=req.prioridad,
                incidencias_ids=[i.id for i in incidencias], abierto_por=str(actor.id), abierto_en=self.ahora(),
                puesto_inhabilitado=req.inhabilitar_puesto,
            ))
            for inc in incidencias:
                inc.estado = EstadoIncidencia.EN_PARTE
                inc.parte_id = parte.id
                self.incidencias.guardar(inc)
            if req.inhabilitar_puesto and puesto.estado != EstadoPuesto.AVERIADO:
                puesto.estado = EstadoPuesto.AVERIADO
                self.puestos.guardar(puesto)
            return parte

    def actualizar(self, parte_id: str, req: ParteUpdate) -> ParteIncidente:
        with self.partes.lock:
            parte = self.obtener(parte_id)
            if not parte.abierto:
                raise Conflicto("El parte está cerrado")
            cambios = req.model_dump(exclude_unset=True)
            if cambios.get("estado") == EstadoParte.CERRADO:
                raise DatosInvalidos("Para cerrar un parte usa POST /partes/{id}/cierre")
            if cambios.get("tecnico_id"):
                tecnico = self.usuarios.por_id(cambios["tecnico_id"])
                if tecnico is None or tecnico.rol != Role.ADMIN or not tecnico.activo:
                    raise DatosInvalidos("tecnico_id debe ser un administrador activo")
            return self.partes.guardar(validar(ParteIncidente, {**parte.model_dump(), **cambios}))

    def cerrar(self, parte_id: str, req: CerrarParteRequest) -> ParteIncidente:
        with self.partes.lock:
            parte = self.obtener(parte_id)
            if not parte.abierto:
                raise Conflicto("El parte ya está cerrado")
            parte.estado = EstadoParte.CERRADO
            parte.resolucion = req.resolucion
            parte.cerrado_en = self.ahora()
            parte = self.partes.guardar(parte)

            for iid in parte.incidencias_ids:
                inc = self.incidencias.por_id(iid)
                if inc is not None:
                    inc.estado = EstadoIncidencia.RESUELTA
                    self.incidencias.guardar(inc)

            puesto = self.puestos.por_id(parte.puesto_id)
            if (puesto is not None and parte.puesto_inhabilitado and puesto.estado == EstadoPuesto.AVERIADO
                    and not self.partes.abiertos_que_inhabilitan(puesto.id)):
                puesto.estado = EstadoPuesto.LIBRE
                self.puestos.guardar(puesto)
            return parte
