import { api } from './client';
import type { Asignatura, CalendarioSemanal, DiaSemana, Grupo, Turno, TurnoCrear } from './types';

/** /services/v1/turnos (R1) */
export const turnosApi = {
  // Asignaturas y grupos
  asignaturas: () => api.get<Asignatura[]>('/turnos/asignaturas'),
  crearAsignatura: (datos: { codigo: string; nombre: string; curso?: string | null }) =>
    api.post<Asignatura>('/turnos/asignaturas', datos),
  borrarAsignatura: (id: string) => api.del(`/turnos/asignaturas/${id}`),
  grupos: (asignatura_id?: string) => api.get<Grupo[]>('/turnos/grupos', { asignatura_id }),
  crearGrupo: (datos: { nombre: string; asignatura_id: string }) => api.post<Grupo>('/turnos/grupos', datos),
  borrarGrupo: (id: string) => api.del(`/turnos/grupos/${id}`),

  // Turnos
  listar: (filtros: { dia?: DiaSemana; profesor_id?: string; grupo_id?: string; asignatura_id?: string } = {}) =>
    api.get<Turno[]>('/turnos', filtros),
  semana: (filtros: { profesor_id?: string; grupo_id?: string } = {}) =>
    api.get<CalendarioSemanal>('/turnos/semana', filtros),
  obtener: (id: string) => api.get<Turno>(`/turnos/${id}`),
  crear: (datos: TurnoCrear) => api.post<Turno>('/turnos', datos),
  editar: (id: string, datos: Partial<TurnoCrear>) => api.patch<Turno>(`/turnos/${id}`, datos),
  borrar: (id: string) => api.del(`/turnos/${id}`),
  asignarPuestos: (id: string, puestos_ids: string[]) => api.put<Turno>(`/turnos/${id}/puestos`, { puestos_ids }),
};
