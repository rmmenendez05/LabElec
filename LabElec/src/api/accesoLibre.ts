import { api } from './client';
import type { DiaSemana, Disponibilidad, EstadoReserva, FranjaLibre, Reserva } from './types';

export interface FranjaCrear {
  dia: DiaSemana;
  hora_inicio: string;
  hora_fin: string;
  aforo_maximo: number;
  descripcion?: string | null;
  activa?: boolean;
}

/** /services/v1/acceso-libre (R2) */
export const accesoLibreApi = {
  franjas: (filtros: { dia?: DiaSemana; incluir_inactivas?: boolean } = {}) =>
    api.get<FranjaLibre[]>('/acceso-libre/franjas', filtros),
  crearFranja: (datos: FranjaCrear) => api.post<FranjaLibre>('/acceso-libre/franjas', datos),
  editarFranja: (id: string, datos: Partial<FranjaCrear>) => api.patch<FranjaLibre>(`/acceso-libre/franjas/${id}`, datos),
  borrarFranja: (id: string) => api.del(`/acceso-libre/franjas/${id}`),
  disponibilidad: (fecha: string) => api.get<Disponibilidad[]>('/acceso-libre/disponibilidad', { fecha }),

  reservas: (filtros: { fecha?: string; franja_id?: string; estado?: EstadoReserva } = {}) =>
    api.get<Reserva[]>('/acceso-libre/reservas', filtros),
  reservar: (datos: { franja_id: string; fecha: string; puesto_id?: string | null }) =>
    api.post<Reserva>('/acceso-libre/reservas', datos),
  cancelar: (id: string) => api.post<Reserva>(`/acceso-libre/reservas/${id}/cancelar`),
  asignarPuesto: (id: string, puesto_id: string | null) =>
    api.patch<Reserva>(`/acceso-libre/reservas/${id}/puesto`, { puesto_id }),
};
