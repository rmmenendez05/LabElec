from __future__ import annotations
from datetime import datetime
from typing import Callable

from core.database import JsonDatabase
from core.errors import Conflicto, DatosInvalidos, NoEncontrado, PermisoDenegado, validar
from auth.model import Profesor, User
from auth.permisos import Permiso, PoliticaAcceso
from auth.repository import UsuarioRepository
from inventario.model import EstadoMaterial, EstadoPrestamo, EstadoReporte, Material, Prestamo, ReporteDefecto
from inventario.repository import MaterialRepository, PrestamoRepository, ReporteRepository
from inventario.schemas import (
    AvisoStock,
    DevolucionRequest,
    MaterialCreate,
    MaterialPublico,
    MaterialUpdate,
    MotivoAviso,
    NecesidadesAsignatura,
    PrestamoCreate,
    ReporteCreate,
)
from turnos.model import MaterialRequerido
from turnos.repository import AsignaturaRepository

Reloj = Callable[[], datetime]


def _material(repo: MaterialRepository, material_id: str, solo_activo: bool = True) -> Material:
    material = repo.por_id(material_id)
    if material is None or (solo_activo and not material.activo):
        raise NoEncontrado("Material no encontrado")
    return material


# ====================================================================== #
# Material y defectos
# ====================================================================== #
class MaterialService:
    def __init__(self, materiales: MaterialRepository, prestamos: PrestamoRepository,
                 reportes: ReporteRepository, ahora: Reloj = datetime.now):
        self.materiales = materiales
        self.prestamos = prestamos
        self.reportes = reportes
        self.ahora = ahora

    @classmethod
    def desde_db(cls, db: JsonDatabase) -> MaterialService:
        return cls(MaterialRepository(db), PrestamoRepository(db), ReporteRepository(db))

    # --------------------------------------------------------------- lectura
    def listar(self, q: str | None = None, categoria: str | None = None, ubicacion: str | None = None,
               estado: EstadoMaterial | None = None, incluir_bajas: bool = False) -> list[MaterialPublico]:
        texto = (q or "").strip().lower()

        def cumple(m: Material) -> bool:
            if not incluir_bajas and not m.activo:
                return False
            if categoria and m.categoria.lower() != categoria.strip().lower():
                return False
            if ubicacion and m.ubicacion.lower() != ubicacion.strip().lower():
                return False
            if estado and m.estado != estado:
                return False
            if texto:
                campos = (m.nombre, m.categoria, m.ubicacion, m.descripcion or "")
                return any(texto in c.lower() for c in campos)
            return True

        materiales = self.materiales.listar(where=cumple)
        return [MaterialPublico.de(m) for m in sorted(materiales, key=lambda m: m.nombre.lower())]

    def categorias(self) -> list[str]:
        return sorted({m.categoria for m in self.materiales.listar(activo=True)}, key=str.lower)

    def obtener(self, material_id: str) -> MaterialPublico:
        return MaterialPublico.de(_material(self.materiales, material_id, solo_activo=False))

    # ------------------------------------------------------- alta/baja/edición
    def crear(self, req: MaterialCreate) -> MaterialPublico:
        return MaterialPublico.de(self.materiales.crear(Material(**req.model_dump())))

    def actualizar(self, material_id: str, req: MaterialUpdate) -> MaterialPublico:
        with self.materiales.lock:
            actual = _material(self.materiales, material_id)
            nuevo = validar(Material, {**actual.model_dump(), **req.model_dump(exclude_unset=True)})
            return MaterialPublico.de(self.materiales.guardar(nuevo))

    def dar_de_baja(self, material_id: str) -> None:
        with self.materiales.lock:
            material = _material(self.materiales, material_id)
            if self.prestamos.activos_de_material(material_id):
                raise Conflicto("El material tiene préstamos activos: regístralos como devueltos antes")
            material.activo = False
            self.materiales.guardar(material)

    # --------------------------------------------------------------- defectos
    def marcar_defectuoso(self, material_id: str, cantidad: int) -> MaterialPublico:
        with self.materiales.lock:
            material = _material(self.materiales, material_id)
            if cantidad > material.disponible:
                raise Conflicto(f"Solo hay {material.disponible} unidades disponibles para marcar")
            material.defectuosos += cantidad
            return MaterialPublico.de(self.materiales.guardar(material))

    def reparar(self, material_id: str, cantidad: int) -> MaterialPublico:
        with self.materiales.lock:
            material = _material(self.materiales, material_id)
            if cantidad > material.defectuosos:
                raise Conflicto(f"Solo hay {material.defectuosos} unidades defectuosas")
            material.defectuosos -= cantidad
            return MaterialPublico.de(self.materiales.guardar(material))

    def reportar(self, material_id: str, req: ReporteCreate, actor: User) -> ReporteDefecto:
        _material(self.materiales, material_id)
        return self.reportes.crear(ReporteDefecto(
            material_id=material_id, autor_id=str(actor.id), cantidad=req.cantidad,
            descripcion=req.descripcion, creado_en=self.ahora(),
        ))

    def listar_reportes(self, estado: EstadoReporte | None = None) -> list[ReporteDefecto]:
        return sorted(self.reportes.listar(estado=estado), key=lambda r: r.creado_en, reverse=True)

    def resolver_reporte(self, reporte_id: str, confirmar: bool, actor: User) -> ReporteDefecto:
        with self.reportes.lock:
            reporte = self.reportes.por_id(reporte_id)
            if reporte is None:
                raise NoEncontrado("Reporte no encontrado")
            if reporte.estado != EstadoReporte.PENDIENTE:
                raise Conflicto("El reporte ya está resuelto")
            if confirmar:
                self.marcar_defectuoso(reporte.material_id, reporte.cantidad)
            reporte.estado = EstadoReporte.CONFIRMADO if confirmar else EstadoReporte.DESCARTADO
            reporte.resuelto_por = str(actor.id)
            reporte.resuelto_en = self.ahora()
            return self.reportes.guardar(reporte)


# ====================================================================== #
# Préstamos
# ====================================================================== #
class PrestamoService:
    def __init__(self, prestamos: PrestamoRepository, materiales: MaterialRepository,
                 usuarios: UsuarioRepository, ahora: Reloj = datetime.now):
        self.prestamos = prestamos
        self.materiales = materiales
        self.usuarios = usuarios
        self.ahora = ahora

    @classmethod
    def desde_db(cls, db: JsonDatabase) -> PrestamoService:
        return cls(PrestamoRepository(db), MaterialRepository(db), UsuarioRepository(db))

    def listar(self, actor: User, estado: EstadoPrestamo | None = None, material_id: str | None = None,
               usuario_id: str | None = None) -> list[Prestamo]:
        if not PoliticaAcceso.tiene_alcance_total(actor, Permiso.PRESTAMOS_VER_PROPIOS):
            usuario_id = str(actor.id)  # solo los suyos, aunque pida otro usuario
        prestamos = self.prestamos.listar(estado=estado, material_id=material_id, usuario_id=usuario_id)
        return sorted(prestamos, key=lambda p: p.fecha_prestamo, reverse=True)

    def obtener(self, prestamo_id: str, actor: User) -> Prestamo:
        prestamo = self._prestamo(prestamo_id)
        if not PoliticaAcceso.puede(actor, Permiso.PRESTAMOS_VER_PROPIOS, prestamo.model_dump()):
            raise PermisoDenegado("Solo puedes ver tus préstamos")
        return prestamo

    def registrar(self, req: PrestamoCreate, actor: User) -> Prestamo:
        usuario = self.usuarios.por_id(req.usuario_id)
        if usuario is None or not usuario.activo:
            raise DatosInvalidos("usuario_id no corresponde a un usuario activo")
        with self.materiales.lock:
            material = _material(self.materiales, req.material_id)
            if req.cantidad > material.disponible:
                raise Conflicto(f"Stock insuficiente: hay {material.disponible} unidades disponibles")
            material.prestados += req.cantidad
            self.materiales.guardar(material)
            return self.prestamos.crear(Prestamo(
                **req.model_dump(), estado=EstadoPrestamo.ACTIVO,
                fecha_prestamo=self.ahora(), registrado_por=str(actor.id),
            ))

    def devolver(self, prestamo_id: str, req: DevolucionRequest) -> Prestamo:
        with self.materiales.lock:
            prestamo = self._prestamo(prestamo_id)
            if prestamo.estado != EstadoPrestamo.ACTIVO:
                raise Conflicto("El préstamo ya está devuelto")
            if req.defectuosos > prestamo.cantidad:
                raise DatosInvalidos("No pueden volver más unidades defectuosas que las prestadas")
            material = _material(self.materiales, prestamo.material_id, solo_activo=False)
            material.prestados -= prestamo.cantidad
            material.defectuosos += req.defectuosos
            self.materiales.guardar(material)

            prestamo.estado = EstadoPrestamo.DEVUELTO
            prestamo.fecha_devolucion = self.ahora()
            prestamo.defectuosos_devueltos = req.defectuosos
            if req.observaciones:
                prestamo.observaciones = req.observaciones
            return self.prestamos.guardar(prestamo)

    def _prestamo(self, prestamo_id: str) -> Prestamo:
        prestamo = self.prestamos.por_id(prestamo_id)
        if prestamo is None:
            raise NoEncontrado("Préstamo no encontrado")
        return prestamo


# ====================================================================== #
# Avisos de stock y necesidades por asignatura
# ====================================================================== #
class StockService:
    def __init__(self, materiales: MaterialRepository, asignaturas: AsignaturaRepository):
        self.materiales = materiales
        self.asignaturas = asignaturas

    @classmethod
    def desde_db(cls, db: JsonDatabase) -> StockService:
        return cls(MaterialRepository(db), AsignaturaRepository(db))

    def avisos(self, actor: User) -> list[AvisoStock]:
        """
        ADMIN: todos los materiales con stock bajo, agotados o insuficientes para alguna asignatura.
        PROFESOR: solo los materiales que necesitan sus asignaturas.
        """
        todos = PoliticaAcceso.tiene_permiso(actor.rol, Permiso.INVENTARIO_GESTIONAR)
        asignaturas = self.asignaturas.listar()
        if not todos:
            mias = set(actor.asignaturas_ids) if isinstance(actor, Profesor) else set()
            asignaturas = [a for a in asignaturas if a.id in mias]

        necesidades: dict[str, list[tuple[str, int]]] = {}
        for a in asignaturas:
            for req in a.materiales_requeridos:
                necesidades.setdefault(req.material_id, []).append((a.id, req.cantidad))

        avisos = []
        for m in self.materiales.listar(activo=True):
            if not todos and m.id not in necesidades:
                continue
            motivos = []
            if m.estado == EstadoMaterial.AGOTADO:
                motivos.append(MotivoAviso.AGOTADO)
            elif m.estado == EstadoMaterial.STOCK_BAJO:
                motivos.append(MotivoAviso.STOCK_BAJO)
            cortas = [asig_id for asig_id, cant in necesidades.get(m.id, []) if m.disponible < cant]
            if cortas:
                motivos.append(MotivoAviso.INSUFICIENTE_PARA_ASIGNATURA)
            if motivos:
                avisos.append(AvisoStock(material=MaterialPublico.de(m), motivos=motivos, asignaturas=cortas))
        return sorted(avisos, key=lambda a: (a.material.disponible, a.material.nombre.lower()))

    def necesidades(self, asignatura_id: str) -> NecesidadesAsignatura:
        asignatura = self._asignatura(asignatura_id)
        return NecesidadesAsignatura(asignatura_id=asignatura.id, materiales=asignatura.materiales_requeridos)

    def fijar_necesidades(self, asignatura_id: str, materiales: list[MaterialRequerido],
                          actor: User) -> NecesidadesAsignatura:
        asignatura = self._asignatura(asignatura_id)
        if not PoliticaAcceso.tiene_permiso(actor.rol, Permiso.INVENTARIO_GESTIONAR):
            if not (isinstance(actor, Profesor) and actor.imparte(asignatura_id)):
                raise PermisoDenegado("Solo puedes indicar el material de tus asignaturas")
        ids = [m.material_id for m in materiales]
        if len(ids) != len(set(ids)):
            raise DatosInvalidos("Hay materiales repetidos")
        for mid in ids:
            _material(self.materiales, mid)
        asignatura.materiales_requeridos = materiales
        guardada = self.asignaturas.guardar(asignatura)
        return NecesidadesAsignatura(asignatura_id=guardada.id, materiales=guardada.materiales_requeridos)

    def _asignatura(self, asignatura_id: str):
        asignatura = self.asignaturas.por_id(asignatura_id)
        if asignatura is None:
            raise NoEncontrado("Asignatura no encontrada")
        return asignatura
