import { Permiso, PERMISOS_POR_ROL, tienePermiso } from '@/auth/permisos';

describe('permisos por rol (copia de la matriz del backend)', () => {
  it('el administrador puede todo salvo reservar plaza para sí mismo', () => {
    for (const p of Object.values(Permiso)) {
      expect(tienePermiso('ADMIN', p)).toBe(p !== Permiso.RESERVAS_CREAR_PROPIAS);
    }
  });

  it('el profesor gestiona sus turnos y abre partes, pero no reserva ni gestiona usuarios', () => {
    expect(tienePermiso('PROFESOR', Permiso.TURNOS_GESTIONAR_PROPIOS)).toBe(true);
    expect(tienePermiso('PROFESOR', Permiso.PARTES_ABRIR)).toBe(true);
    expect(tienePermiso('PROFESOR', Permiso.ASIGNATURA_MATERIAL_INDICAR)).toBe(true);
    expect(tienePermiso('PROFESOR', Permiso.TURNOS_GESTIONAR_TODOS)).toBe(false);
    expect(tienePermiso('PROFESOR', Permiso.RESERVAS_CREAR_PROPIAS)).toBe(false);
    expect(tienePermiso('PROFESOR', Permiso.USUARIOS_GESTIONAR)).toBe(false);
  });

  it('el alumno reserva, reporta y notifica, pero no gestiona', () => {
    expect(tienePermiso('ALUMNO', Permiso.RESERVAS_CREAR_PROPIAS)).toBe(true);
    expect(tienePermiso('ALUMNO', Permiso.MATERIAL_REPORTAR_DEFECTUOSO)).toBe(true);
    expect(tienePermiso('ALUMNO', Permiso.INCIDENCIAS_NOTIFICAR)).toBe(true);
    expect(tienePermiso('ALUMNO', Permiso.INVENTARIO_GESTIONAR)).toBe(false);
    expect(tienePermiso('ALUMNO', Permiso.PARTES_ABRIR)).toBe(false);
    expect(tienePermiso('ALUMNO', Permiso.STOCK_AVISOS_VER)).toBe(false);
  });

  it('todos los roles pueden ver turnos, acceso libre, inventario y puestos', () => {
    for (const rol of ['ADMIN', 'PROFESOR', 'ALUMNO'] as const) {
      for (const p of [Permiso.TURNOS_VER, Permiso.ACCESO_LIBRE_VER, Permiso.INVENTARIO_VER, Permiso.PUESTOS_VER]) {
        expect(PERMISOS_POR_ROL[rol].has(p)).toBe(true);
      }
    }
  });

  it('sin rol (sin sesión) no hay permisos', () => {
    expect(tienePermiso(null, Permiso.TURNOS_VER)).toBe(false);
    expect(tienePermiso(undefined, Permiso.TURNOS_VER)).toBe(false);
  });
});
