import { api } from './client';
import type {
  EstadoIncidencia,
  EstadoParte,
  EstadoPuesto,
  Incidencia,
  ParteIncidente,
  Prioridad,
  Puesto,
  PuestoEnMapa,
} from './types';

export interface PuestoCrear {
  codigo: string;
  nombre?: string | null;
  fila: number;
  columna: number;
  equipos?: string[];
  observaciones?: string | null;
}

export const PRIORIDADES: Prioridad[] = ['BAJA', 'MEDIA', 'ALTA'];

/** /services/v1/puestos (R4) */
export const puestosApi = {
  listar: (estado?: EstadoPuesto) => api.get<Puesto[]>('/puestos', { estado }),
  mapa: (fecha?: string, hora?: string) => api.get<PuestoEnMapa[]>('/puestos/mapa', { fecha, hora }),
  obtener: (id: string) => api.get<Puesto>(`/puestos/${id}`),
  crear: (datos: PuestoCrear) => api.post<Puesto>('/puestos', datos),
  editar: (id: string, datos: Partial<PuestoCrear>) => api.patch<Puesto>(`/puestos/${id}`, datos),
  darDeBaja: (id: string) => api.del(`/puestos/${id}`),
  cambiarEstado: (id: string, estado: EstadoPuesto) => api.patch<Puesto>(`/puestos/${id}/estado`, { estado }),

  notificar: (puesto_id: string, descripcion: string) =>
    api.post<Incidencia>('/puestos/incidencias', { puesto_id, descripcion }),
  incidencias: (filtros: { estado?: EstadoIncidencia; puesto_id?: string } = {}) =>
    api.get<Incidencia[]>('/puestos/incidencias', filtros),
  descartarIncidencia: (id: string) => api.post<Incidencia>(`/puestos/incidencias/${id}/descartar`),

  abrirParte: (datos: {
    puesto_id: string;
    titulo: string;
    descripcion?: string;
    prioridad?: Prioridad;
    incidencias_ids?: string[];
    inhabilitar_puesto?: boolean;
  }) => api.post<ParteIncidente>('/puestos/partes', datos),
  partes: (filtros: { estado?: EstadoParte; puesto_id?: string } = {}) =>
    api.get<ParteIncidente[]>('/puestos/partes', filtros),
  parte: (id: string) => api.get<ParteIncidente>(`/puestos/partes/${id}`),
  gestionarParte: (id: string, datos: { estado?: EstadoParte; prioridad?: Prioridad; tecnico_id?: string | null }) =>
    api.patch<ParteIncidente>(`/puestos/partes/${id}`, datos),
  cerrarParte: (id: string, resolucion: string) =>
    api.post<ParteIncidente>(`/puestos/partes/${id}/cierre`, { resolucion }),
};
