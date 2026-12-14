import { api } from './client';
import type { CrearUsuario, RegistroAlumno, Rol, TokenResponse, UsuarioPublico } from './types';

/** /services/v1/auth */
export const authApi = {
  login: (email: string, password: string) =>
    api.postForm<TokenResponse>('/auth/token', { username: email, password, grant_type: 'password' }),
  registrar: (datos: RegistroAlumno) => api.post<TokenResponse>('/auth/register', datos),
  me: () => api.get<UsuarioPublico>('/auth/me'),
  editarPerfil: (datos: { nombre?: string; apellidos?: string }) => api.patch<UsuarioPublico>('/auth/me', datos),
  cambiarPassword: (password_actual: string, password_nueva: string) =>
    api.patch<void>('/auth/me/password', { password_actual, password_nueva }),
  logout: () => api.post<void>('/auth/logout'),
};

/** /services/v1/auth/users (solo ADMIN) */
export const usuariosApi = {
  listar: (filtros: { rol?: Rol; activo?: boolean } = {}) => api.get<UsuarioPublico[]>('/auth/users', filtros),
  obtener: (id: string) => api.get<UsuarioPublico>(`/auth/users/${id}`),
  crear: (datos: CrearUsuario) => api.post<UsuarioPublico>('/auth/users', datos),
  editar: (id: string, datos: Record<string, unknown>) => api.patch<UsuarioPublico>(`/auth/users/${id}`, datos),
  cambiarEstado: (id: string, activo: boolean) => api.patch<UsuarioPublico>(`/auth/users/${id}/estado`, { activo }),
  resetPassword: (id: string) => api.post<{ password_temporal: string }>(`/auth/users/${id}/reset-password`),
};
