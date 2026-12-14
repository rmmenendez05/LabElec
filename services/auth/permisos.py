from __future__ import annotations
from enum import StrEnum
from typing import TYPE_CHECKING, Any

from auth.model import Role

if TYPE_CHECKING:
    from auth.model import User


class Permiso(StrEnum):
    """Permisos del sistema. El valor es el scope OAuth2 que viaja en el JWT."""

    USUARIOS_GESTIONAR = "usuarios:gestionar"
    TURNOS_VER = "turnos:ver"
    TURNOS_GESTIONAR_TODOS = "turnos:gestionar_todos"
    TURNOS_GESTIONAR_PROPIOS = "turnos:gestionar_propios"
    ACCESO_LIBRE_VER = "acceso_libre:ver"
    ACCESO_LIBRE_CONFIGURAR = "acceso_libre:configurar"
    RESERVAS_CREAR_PROPIAS = "reservas:crear_propias"
    RESERVAS_GESTIONAR_TODAS = "reservas:gestionar_todas"
    INVENTARIO_VER = "inventario:ver"
    INVENTARIO_GESTIONAR = "inventario:gestionar"
    PRESTAMOS_REGISTRAR = "prestamos:registrar"
    PRESTAMOS_VER_PROPIOS = "prestamos:ver_propios"
    MATERIAL_MARCAR_DEFECTUOSO = "material:marcar_defectuoso"
    MATERIAL_REPORTAR_DEFECTUOSO = "material:reportar_defectuoso"
    ASIGNATURA_MATERIAL_INDICAR = "asignatura:material_indicar"
    STOCK_AVISOS_VER = "stock:avisos_ver"
    PUESTOS_VER = "puestos:ver"
    PUESTOS_GESTIONAR = "puestos:gestionar"
    PUESTOS_ASIGNAR = "puestos:asignar"
    INCIDENCIAS_NOTIFICAR = "incidencias:notificar"
    PARTES_ABRIR = "partes:abrir"
    PARTES_GESTIONAR = "partes:gestionar"


class PoliticaAcceso:
    """Matriz de permisos por rol (página 4 del diagrama)."""

    PERMISOS_POR_ROL: dict[Role, frozenset[Permiso]] = {
        # El administrador puede todo salvo reservar plaza para sí mismo.
        Role.ADMIN: frozenset(Permiso) - {Permiso.RESERVAS_CREAR_PROPIAS},
        Role.PROFESOR: frozenset({
            Permiso.TURNOS_VER,
            Permiso.TURNOS_GESTIONAR_PROPIOS,
            Permiso.ACCESO_LIBRE_VER,
            Permiso.INVENTARIO_VER,
            Permiso.PRESTAMOS_VER_PROPIOS,
            Permiso.STOCK_AVISOS_VER,             # solo de sus asignaturas
            Permiso.MATERIAL_MARCAR_DEFECTUOSO,
            Permiso.MATERIAL_REPORTAR_DEFECTUOSO,
            Permiso.ASIGNATURA_MATERIAL_INDICAR,  # solo sus asignaturas
            Permiso.PUESTOS_VER,
            Permiso.PUESTOS_ASIGNAR,              # solo a sus turnos
            Permiso.INCIDENCIAS_NOTIFICAR,
            Permiso.PARTES_ABRIR,
        }),
        Role.ALUMNO: frozenset({
            Permiso.TURNOS_VER,
            Permiso.ACCESO_LIBRE_VER,
            Permiso.RESERVAS_CREAR_PROPIAS,       # reservar y cancelar las suyas
            Permiso.INVENTARIO_VER,
            Permiso.PRESTAMOS_VER_PROPIOS,
            Permiso.MATERIAL_REPORTAR_DEFECTUOSO,
            Permiso.PUESTOS_VER,
            Permiso.INCIDENCIAS_NOTIFICAR,
        }),
    }

    # Permisos «sobre lo suyo» y el permiso que da el mismo alcance sobre todo.
    ALCANCE_TOTAL: dict[Permiso, Permiso] = {
        Permiso.TURNOS_GESTIONAR_PROPIOS: Permiso.TURNOS_GESTIONAR_TODOS,
        Permiso.RESERVAS_CREAR_PROPIAS: Permiso.RESERVAS_GESTIONAR_TODAS,
        Permiso.PRESTAMOS_VER_PROPIOS: Permiso.PRESTAMOS_REGISTRAR,
    }

    # Campos de un recurso que pueden identificar a su dueño.
    CAMPOS_PROPIETARIO = ("profesor_id", "alumno_id", "usuario_id")

    @classmethod
    def permisos(cls, rol: Role) -> frozenset[Permiso]:
        return cls.PERMISOS_POR_ROL.get(rol, frozenset())

    @classmethod
    def tiene_permiso(cls, rol: Role, p: Permiso) -> bool:
        return p in cls.permisos(rol)

    @classmethod
    def es_propietario(cls, u: User, recurso: dict[str, Any]) -> bool:
        uid = str(u.id)
        return any(str(recurso.get(campo)) == uid for campo in cls.CAMPOS_PROPIETARIO if recurso.get(campo))

    @classmethod
    def puede(cls, u: User, p: Permiso, recurso: dict[str, Any] | None = None) -> bool:
        """
        ¿Puede ``u`` hacer ``p``? Si ``p`` es un permiso «sobre lo suyo» y se pasa
        el recurso, además comprueba la propiedad, salvo que el rol tenga el
        permiso de alcance total (por ejemplo, el admin con TURNOS_GESTIONAR_TODOS).
        """
        if not u.activo:
            return False
        total = cls.ALCANCE_TOTAL.get(p)
        if total is not None and cls.tiene_permiso(u.rol, total):
            return True
        if not cls.tiene_permiso(u.rol, p):
            return False
        if total is not None and recurso is not None:
            return cls.es_propietario(u, recurso)
        return True

    @classmethod
    def tiene_alcance_total(cls, u: User, p: Permiso) -> bool:
        """¿El usuario puede hacer ``p`` sobre los recursos de cualquiera (no solo los suyos)?"""
        total = cls.ALCANCE_TOTAL.get(p, p)
        return cls.tiene_permiso(u.rol, total)

    @classmethod
    def exigir(cls, u: User, p: Permiso, recurso: dict[str, Any] | None = None) -> None:
        """Como ``puede``, pero lanza ``PermisoDenegado`` (403)."""
        if not cls.puede(u, p, recurso):
            from core.errors import PermisoDenegado
            raise PermisoDenegado()
