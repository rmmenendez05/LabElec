from __future__ import annotations
from collections import Counter
from datetime import date, datetime
from typing import Callable

from core.database import JsonDatabase
from core.errors import Conflicto, DatosInvalidos, NoEncontrado, PermisoDenegado, validar
from core.horario import DiaSemana
from auth.model import User
from auth.permisos import Permiso, PoliticaAcceso
from acceso_libre.model import EstadoReserva, FranjaLibre, Reserva
from acceso_libre.repository import FranjaRepository, ReservaRepository
from acceso_libre.schemas import Disponibilidad, FranjaCreate, FranjaUpdate, ReservaCreate
from puestos.model import Puesto
from puestos.repository import PuestoRepository
from turnos.repository import TurnoRepository

Reloj = Callable[[], datetime]


# ====================================================================== #
# Franjas de acceso libre
# ====================================================================== #
class FranjaService:
    def __init__(self, franjas: FranjaRepository, reservas: ReservaRepository, turnos: TurnoRepository,
                 puestos: PuestoRepository, ahora: Reloj = datetime.now):
        self.franjas = franjas
        self.reservas = reservas
        self.turnos = turnos
        self.puestos = puestos
        self.ahora = ahora

    @classmethod
    def desde_db(cls, db: JsonDatabase, ahora: Reloj = datetime.now) -> FranjaService:
        return cls(FranjaRepository(db), ReservaRepository(db), TurnoRepository(db), PuestoRepository(db), ahora)

    def listar(self, dia: DiaSemana | None = None, incluir_inactivas: bool = False) -> list[FranjaLibre]:
        franjas = self.franjas.listar(dia=dia, activa=None if incluir_inactivas else True)
        return sorted(franjas, key=lambda f: (f.dia.orden, f.hora_inicio))

    def obtener(self, franja_id: str) -> FranjaLibre:
        franja = self.franjas.por_id(franja_id)
        if franja is None:
            raise NoEncontrado("Franja no encontrada")
        return franja

    def crear(self, req: FranjaCreate) -> FranjaLibre:
        franja = validar(FranjaLibre, req.model_dump())
        with self.franjas.lock:
            if franja.activa:
                self._comprobar_solapes(franja)
            return self.franjas.crear(franja)

    def actualizar(self, franja_id: str, req: FranjaUpdate) -> FranjaLibre:
        with self.franjas.lock:
            actual = self.obtener(franja_id)
            cambios = req.model_dump(exclude_unset=True)
            nueva = validar(FranjaLibre, {**actual.model_dump(), **cambios})
            if nueva.activa:
                self._comprobar_solapes(nueva)

            futuras = self.reservas.activas_desde(franja_id, self.ahora().date())
            horario_cambia = (nueva.dia, nueva.hora_inicio, nueva.hora_fin) != (
                actual.dia, actual.hora_inicio, actual.hora_fin)
            if futuras and (horario_cambia or not nueva.activa):
                raise Conflicto("La franja tiene reservas futuras: no se puede cambiar su horario ni desactivarla")
            por_fecha = Counter(r.fecha for r in futuras)
            if por_fecha and max(por_fecha.values()) > nueva.aforo_maximo:
                raise Conflicto("Hay fechas con más reservas que el nuevo aforo máximo")
            return self.franjas.guardar(nueva)

    def eliminar(self, franja_id: str) -> None:
        with self.franjas.lock:
            self.obtener(franja_id)
            if self.reservas.activas_desde(franja_id, self.ahora().date()):
                raise Conflicto("La franja tiene reservas futuras activas: cancélalas o desactiva la franja")
            self.franjas.eliminar(franja_id)

    def disponibilidad(self, fecha: date) -> list[Disponibilidad]:
        dia = DiaSemana.de_fecha(fecha)
        if dia is None:
            return []
        puestos = [p for p in self.puestos.activos() if p.disponible]
        resultado = []
        for franja in self.listar(dia=dia):
            activas = self.reservas.activas(franja.id, fecha)
            ocupados = {r.puesto_id for r in activas if r.puesto_id}
            resultado.append(Disponibilidad(
                franja=franja,
                fecha=fecha,
                aforo_maximo=franja.aforo_maximo,
                plazas_ocupadas=len(activas),
                plazas_libres=max(franja.aforo_maximo - len(activas), 0),
                puestos_libres=[p.id for p in puestos if p.id not in ocupados],
            ))
        return resultado

    def _comprobar_solapes(self, franja: FranjaLibre) -> None:
        for turno in self.turnos.del_dia(franja.dia):
            if franja.solapa_con(turno):
                raise Conflicto(f"La franja coincide con un turno de clase ({turno.texto()})")
        for otra in self.franjas.activas_del_dia(franja.dia):
            if otra.id != franja.id and franja.solapa_con(otra):
                raise Conflicto(f"La franja se solapa con otra franja de acceso libre ({otra.texto()})")


# ====================================================================== #
# Reservas
# ====================================================================== #
class ReservaService:
    def __init__(self, reservas: ReservaRepository, franjas: FranjaRepository, puestos: PuestoRepository,
                 ahora: Reloj = datetime.now):
        self.reservas = reservas
        self.franjas = franjas
        self.puestos = puestos
        self.ahora = ahora

    @classmethod
    def desde_db(cls, db: JsonDatabase, ahora: Reloj = datetime.now) -> ReservaService:
        return cls(ReservaRepository(db), FranjaRepository(db), PuestoRepository(db), ahora)

    def listar(self, actor: User, fecha: date | None = None, franja_id: str | None = None,
               estado: EstadoReserva | None = None) -> list[Reserva]:
        alumno_id = None if self._gestiona_todas(actor) else str(actor.id)
        reservas = self.reservas.listar(alumno_id=alumno_id, fecha=fecha, franja_id=franja_id, estado=estado)
        return sorted(reservas, key=lambda r: (r.fecha, r.creada_en))

    def obtener(self, reserva_id: str, actor: User) -> Reserva:
        reserva = self._reserva(reserva_id)
        if not self._gestiona_todas(actor) and not reserva.es_de(str(actor.id)):
            raise PermisoDenegado("Solo puedes ver tus reservas")
        return reserva

    def crear(self, req: ReservaCreate, alumno: User) -> Reserva:
        if not PoliticaAcceso.tiene_permiso(alumno.rol, Permiso.RESERVAS_CREAR_PROPIAS):
            raise PermisoDenegado("Solo los alumnos pueden reservar")
        with self.reservas.lock:
            franja = self.franjas.por_id(req.franja_id)
            if franja is None or not franja.activa:
                raise NoEncontrado("Franja no encontrada o inactiva")
            self._comprobar_fecha(franja, req.fecha)

            activas = self.reservas.activas(franja.id, req.fecha)
            if any(r.es_de(str(alumno.id)) for r in activas):
                raise Conflicto("Ya tienes una reserva en esa franja y fecha")
            if len(activas) >= franja.aforo_maximo:
                raise Conflicto("Aforo completo: no quedan plazas en esa franja")
            if req.puesto_id:
                self._comprobar_puesto(req.puesto_id, activas)

            return self.reservas.crear(Reserva(
                franja_id=franja.id,
                fecha=req.fecha,
                alumno_id=str(alumno.id),
                puesto_id=req.puesto_id,
                creada_en=self.ahora(),
            ))

    def cancelar(self, reserva_id: str, actor: User) -> Reserva:
        with self.reservas.lock:
            reserva = self._reserva(reserva_id)
            admin = self._gestiona_todas(actor)
            if not admin and not reserva.es_de(str(actor.id)):
                raise PermisoDenegado("Solo puedes cancelar tus reservas")
            if reserva.estado != EstadoReserva.ACTIVA:
                raise Conflicto("La reserva ya está cancelada")
            if not admin:
                franja = self.franjas.por_id(reserva.franja_id)
                if franja and datetime.combine(reserva.fecha, franja.hora_inicio) <= self.ahora():
                    raise Conflicto("La franja ya ha empezado: no se puede cancelar")
            reserva.estado = EstadoReserva.CANCELADA
            reserva.cancelada_en = self.ahora()
            return self.reservas.guardar(reserva)

    def asignar_puesto(self, reserva_id: str, puesto_id: str | None) -> Reserva:
        with self.reservas.lock:
            reserva = self._reserva(reserva_id)
            if reserva.estado != EstadoReserva.ACTIVA:
                raise Conflicto("La reserva está cancelada")
            if puesto_id:
                otras = [r for r in self.reservas.activas(reserva.franja_id, reserva.fecha) if r.id != reserva.id]
                self._comprobar_puesto(puesto_id, otras)
            reserva.puesto_id = puesto_id
            return self.reservas.guardar(reserva)

    # ---------------------------------------------------------------- reglas
    def _comprobar_fecha(self, franja: FranjaLibre, fecha: date) -> None:
        if fecha < self.ahora().date():
            raise DatosInvalidos("No se puede reservar en una fecha pasada")
        if DiaSemana.de_fecha(fecha) != franja.dia:
            raise DatosInvalidos(f"La fecha {fecha.isoformat()} no es {franja.dia}")
        if fecha == self.ahora().date() and franja.hora_fin <= self.ahora().time():
            raise DatosInvalidos("La franja de hoy ya ha terminado")

    def _comprobar_puesto(self, puesto_id: str, activas: list[Reserva]) -> Puesto:
        puesto = self.puestos.por_id(puesto_id)
        if puesto is None or not puesto.activo:
            raise NoEncontrado("Puesto no encontrado")
        if not puesto.disponible:
            raise Conflicto("El puesto está averiado")
        if any(r.puesto_id == puesto_id for r in activas):
            raise Conflicto("El puesto ya está reservado en esa franja")
        return puesto

    def _reserva(self, reserva_id: str) -> Reserva:
        reserva = self.reservas.por_id(reserva_id)
        if reserva is None:
            raise NoEncontrado("Reserva no encontrada")
        return reserva

    @staticmethod
    def _gestiona_todas(actor: User) -> bool:
        return PoliticaAcceso.tiene_permiso(actor.rol, Permiso.RESERVAS_GESTIONAR_TODAS)
