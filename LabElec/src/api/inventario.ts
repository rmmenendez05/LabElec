import { api } from './client';
import type {
  AvisoStock,
  EstadoMaterial,
  EstadoPrestamo,
  EstadoReporte,
  Material,
  MaterialCrear,
  MaterialRequerido,
  NecesidadesAsignatura,
  Prestamo,
  ReporteDefecto,
} from './types';

export interface FiltroMateriales {
  q?: string;
  categoria?: string;
  ubicacion?: string;
  estado?: EstadoMaterial;
  incluir_bajas?: boolean;
}

/** /services/v1/inventario (R3) */
export const inventarioApi = {
  materiales: (filtro: FiltroMateriales = {}) => api.get<Material[]>('/inventario/materiales', { ...filtro }),
  categorias: () => api.get<string[]>('/inventario/categorias'),
  obtener: (id: string) => api.get<Material>(`/inventario/materiales/${id}`),
  crear: (datos: MaterialCrear) => api.post<Material>('/inventario/materiales', datos),
  editar: (id: string, datos: Partial<MaterialCrear>) => api.patch<Material>(`/inventario/materiales/${id}`, datos),
  darDeBaja: (id: string) => api.del(`/inventario/materiales/${id}`),

  marcarDefectuoso: (id: string, cantidad: number, descripcion?: string) =>
    api.post<Material>(`/inventario/materiales/${id}/defectuosos`, { cantidad, descripcion }),
  reparar: (id: string, cantidad: number) => api.post<Material>(`/inventario/materiales/${id}/reparaciones`, { cantidad }),
  reportar: (id: string, cantidad: number, descripcion: string) =>
    api.post<ReporteDefecto>(`/inventario/materiales/${id}/reportes`, { cantidad, descripcion }),
  reportes: (estado?: EstadoReporte) => api.get<ReporteDefecto[]>('/inventario/reportes', { estado }),
  resolverReporte: (id: string, confirmar: boolean) =>
    api.post<ReporteDefecto>(`/inventario/reportes/${id}/resolver`, { confirmar }),

  prestamos: (filtros: { estado?: EstadoPrestamo; material_id?: string; usuario_id?: string } = {}) =>
    api.get<Prestamo[]>('/inventario/prestamos', filtros),
  prestar: (datos: { material_id: string; usuario_id: string; cantidad: number; fecha_devolucion_prevista?: string | null }) =>
    api.post<Prestamo>('/inventario/prestamos', datos),
  devolver: (id: string, defectuosos = 0) => api.post<Prestamo>(`/inventario/prestamos/${id}/devolucion`, { defectuosos }),

  avisos: () => api.get<AvisoStock[]>('/inventario/avisos-stock'),
  necesidades: (asignaturaId: string) =>
    api.get<NecesidadesAsignatura>(`/inventario/asignaturas/${asignaturaId}/materiales`),
  fijarNecesidades: (asignaturaId: string, materiales: MaterialRequerido[]) =>
    api.put<NecesidadesAsignatura>(`/inventario/asignaturas/${asignaturaId}/materiales`, { materiales }),
};
