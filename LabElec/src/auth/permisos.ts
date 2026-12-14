import type { Rol } from '@/api/types';

/**
 * Copia de PoliticaAcceso.PERMISOS_POR_ROL (services/auth/permisos.py).
 * Solo decide qué se MUESTRA; la seguridad real la aplica el backend (403).
 */
export const Permiso = {
  USUARIOS_GESTIONAR: 'usuarios:gestionar',
  TURNOS_VER: 'turnos:ver',
  TURNOS_GESTIONAR_TODOS: 'turnos:gestionar_todos',
  TURNOS_GESTIONAR_PROPIOS: 'turnos:gestionar_propios',
  ACCESO_LIBRE_VER: 'acceso_libre:ver',
  ACCESO_LIBRE_CONFIGURAR: 'acceso_libre:configurar',
  RESERVAS_CREAR_PROPIAS: 'reservas:crear_propias',
  RESERVAS_GESTIONAR_TODAS: 'reservas:gestionar_todas',
  INVENTARIO_VER: 'inventario:ver',
  INVENTARIO_GESTIONAR: 'inventario:gestionar',
  PRESTAMOS_REGISTRAR: 'prestamos:registrar',
  PRESTAMOS_VER_PROPIOS: 'prestamos:ver_propios',
  MATERIAL_MARCAR_DEFECTUOSO: 'material:marcar_defectuoso',
  MATERIAL_REPORTAR_DEFECTUOSO: 'material:reportar_defectuoso',
  ASIGNATURA_MATERIAL_INDICAR: 'asignatura:material_indicar',
  STOCK_AVISOS_VER: 'stock:avisos_ver',
  PUESTOS_VER: 'puestos:ver',
  PUESTOS_GESTIONAR: 'puestos:gestionar',
  PUESTOS_ASIGNAR: 'puestos:asignar',
  INCIDENCIAS_NOTIFICAR: 'incidencias:notificar',
  PARTES_ABRIR: 'partes:abrir',
  PARTES_GESTIONAR: 'partes:gestionar',
} as const;

// Mismo nombre para el objeto y su tipo (patrón de «enum» con const), a propósito.
// eslint-disable-next-line @typescript-eslint/no-redeclare
export type Permiso = (typeof Permiso)[keyof typeof Permiso];

const TODOS = Object.values(Permiso) as Permiso[];

export const PERMISOS_POR_ROL: Record<Rol, ReadonlySet<Permiso>> = {
  // El administrador puede todo salvo reservar plaza para sí mismo.
  ADMIN: new Set(TODOS.filter((p) => p !== Permiso.RESERVAS_CREAR_PROPIAS)),
  PROFESOR: new Set<Permiso>([
    Permiso.TURNOS_VER,
    Permiso.TURNOS_GESTIONAR_PROPIOS,
    Permiso.ACCESO_LIBRE_VER,
    Permiso.INVENTARIO_VER,
    Permiso.PRESTAMOS_VER_PROPIOS,
    Permiso.STOCK_AVISOS_VER,
    Permiso.MATERIAL_MARCAR_DEFECTUOSO,
    Permiso.MATERIAL_REPORTAR_DEFECTUOSO,
    Permiso.ASIGNATURA_MATERIAL_INDICAR,
    Permiso.PUESTOS_VER,
    Permiso.PUESTOS_ASIGNAR,
    Permiso.INCIDENCIAS_NOTIFICAR,
    Permiso.PARTES_ABRIR,
  ]),
  ALUMNO: new Set<Permiso>([
    Permiso.TURNOS_VER,
    Permiso.ACCESO_LIBRE_VER,
    Permiso.RESERVAS_CREAR_PROPIAS,
    Permiso.INVENTARIO_VER,
    Permiso.PRESTAMOS_VER_PROPIOS,
    Permiso.MATERIAL_REPORTAR_DEFECTUOSO,
    Permiso.PUESTOS_VER,
    Permiso.INCIDENCIAS_NOTIFICAR,
  ]),
};

export function tienePermiso(rol: Rol | null | undefined, p: Permiso): boolean {
  return !!rol && PERMISOS_POR_ROL[rol].has(p);
}
