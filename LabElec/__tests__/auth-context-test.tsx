import { act, renderHook, waitFor } from '@testing-library/react-native';

import { api } from '@/api/client';
import { AuthProvider, useAuth } from '@/auth/AuthContext';
import { Permiso } from '@/auth/permisos';
import { tokenStorage } from '@/auth/tokenStorage';
import { simularApi, tokenDe, usuarioDe } from './utils/fetch';

async function montar() {
  const hook = await renderHook(() => useAuth(), { wrapper: AuthProvider });
  await waitFor(() => expect(hook.result.current.cargando).toBe(false));
  return hook;
}

beforeEach(() => {
  api.setToken(null);
});

describe('AuthContext: sesión', () => {
  it('sin token guardado arranca sin sesión y sin llamar al backend', async () => {
    const { mock } = simularApi({});
    const { result } = await montar();
    expect(result.current.usuario).toBeNull();
    expect(mock).not.toHaveBeenCalled();
  });

  it('restaura la sesión guardada pidiendo /auth/me', async () => {
    await tokenStorage.guardar('token-guardado');
    const { peticiones } = simularApi({ 'GET /auth/me': { json: usuarioDe('PROFESOR') } });
    const { result } = await montar();
    expect(result.current.usuario?.rol).toBe('PROFESOR');
    expect(result.current.token).toBe('token-guardado');
    expect(peticiones[0].headers.Authorization).toBe('Bearer token-guardado');
  });

  it('si el token guardado ya no vale, lo borra y vuelve al login', async () => {
    await tokenStorage.guardar('caducado');
    simularApi({ 'GET /auth/me': { status: 401, json: { detail: 'Token caducado' } } });
    const { result } = await montar();
    expect(result.current.usuario).toBeNull();
    await expect(tokenStorage.leer()).resolves.toBeNull();
    expect(api.getToken()).toBeNull();
  });

  it('login guarda el token y expone los permisos del rol', async () => {
    const { peticiones } = simularApi({ 'POST /auth/token': { json: tokenDe('ALUMNO') } });
    const { result } = await montar();

    await act(async () => {
      await result.current.login('  alumno@labelec.es ', 'secreto123');
    });

    expect(peticiones[0].body).toContain('username=alumno%40labelec.es');
    expect(result.current.usuario?.rol).toBe('ALUMNO');
    await expect(tokenStorage.leer()).resolves.toBe('token-ALUMNO');
    expect(result.current.puede(Permiso.RESERVAS_CREAR_PROPIAS)).toBe(true);
    expect(result.current.puede(Permiso.USUARIOS_GESTIONAR)).toBe(false);
  });

  it('un login fallido propaga el error del backend y no inicia sesión', async () => {
    simularApi({ 'POST /auth/token': { status: 401, json: { detail: 'Credenciales incorrectas' } } });
    const { result } = await montar();
    await act(async () => {
      await expect(result.current.login('a@labelec.es', 'mal')).rejects.toThrow('Credenciales incorrectas');
    });
    expect(result.current.usuario).toBeNull();
  });

  it('registro guarda el token y expone al alumno', async () => {
    const { peticiones } = simularApi({ 'POST /auth/register': { json: tokenDe('ALUMNO'), status: 201 } });
    const { result } = await montar();

    await act(async () => {
      await result.current.registrar({
        email: 'nuevo@labelec.es',
        password: 'Secreta123',
        nombre: 'Ana',
        apellidos: 'López',
        grupo_id: 'ELEC1-A',
        curso: '2º',
      });
    });

    expect(peticiones[0].ruta).toBe('/auth/register');
    expect(JSON.parse(peticiones[0].body ?? '{}')).toEqual({
      email: 'nuevo@labelec.es',
      password: 'Secreta123',
      nombre: 'Ana',
      apellidos: 'López',
      grupo_id: 'ELEC1-A',
      curso: '2º',
    });
    expect(result.current.usuario?.rol).toBe('ALUMNO');
    await expect(tokenStorage.leer()).resolves.toBe('token-ALUMNO');
  });

  it('logout revoca el token en el backend y limpia la sesión', async () => {
    const { peticiones } = simularApi({
      'POST /auth/token': { json: tokenDe('ADMIN') },
      'POST /auth/logout': { status: 204 },
    });
    const { result } = await montar();
    await act(async () => {
      await result.current.login('admin@labelec.es', 'secreto123');
    });
    await act(async () => {
      await result.current.logout();
    });
    expect(peticiones.map((p) => `${p.metodo} ${p.ruta}`)).toContain('POST /auth/logout');
    expect(result.current.usuario).toBeNull();
    await expect(tokenStorage.leer()).resolves.toBeNull();
  });

  it('un 401 en cualquier petición posterior cierra la sesión', async () => {
    simularApi({
      'POST /auth/token': { json: tokenDe('PROFESOR') },
      'GET /turnos/semana': { status: 401, json: { detail: 'Token revocado' } },
    });
    const { result } = await montar();
    await act(async () => {
      await result.current.login('profesor@labelec.es', 'secreto123');
    });
    await act(async () => {
      await api.get('/turnos/semana').catch(() => undefined);
    });
    await waitFor(() => expect(result.current.usuario).toBeNull());
  });

  it('useAuth fuera del proveedor da un error claro', async () => {
    jest.spyOn(console, 'error').mockImplementation(() => undefined);
    await expect(renderHook(() => useAuth())).rejects.toThrow('useAuth debe usarse dentro de <AuthProvider>');
  });
});
