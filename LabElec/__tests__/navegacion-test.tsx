import { act, fireEvent, renderRouter, screen, waitFor } from 'expo-router/testing-library';

import { api } from '@/api/client';
import { tokenStorage } from '@/auth/tokenStorage';
import { simularApi, tokenDe, usuarioDe } from './utils/fetch';

const semanaVacia = { LUNES: [], MARTES: [], MIERCOLES: [], JUEVES: [], VIERNES: [] };

/** Respuestas mínimas para que cargue la pestaña de turnos. */
const backendBasico = (rol: 'ADMIN' | 'PROFESOR' | 'ALUMNO') => ({
  'GET /auth/me': { json: usuarioDe(rol) },
  'POST /auth/token': { json: tokenDe(rol) },
  'GET /turnos/semana': { json: semanaVacia },
});

beforeEach(() => {
  api.setToken(null);
});

describe('navegación de la app (Expo Router con las rutas reales de src/app)', () => {
  it('sin sesión, cualquier ruta lleva al login', async () => {
    simularApi({});
    await renderRouter('./src/app', { initialUrl: '/inventario' });
    expect(await screen.findByText('Entrar')).toBeOnTheScreen();
    expect(screen).toHavePathname('/login');
  });

  it('el login valida los campos antes de llamar al backend', async () => {
    const { mock } = simularApi({});
    await renderRouter('./src/app', { initialUrl: '/login' });
    await fireEvent.press(await screen.findByText('Entrar'));
    expect(screen.getByText('Introduce un email válido')).toBeOnTheScreen();
    expect(screen.getByText('Introduce la contraseña')).toBeOnTheScreen();
    expect(mock).not.toHaveBeenCalled();
  });

  it('muestra el error del backend si las credenciales no valen', async () => {
    simularApi({ 'POST /auth/token': { status: 401, json: { detail: 'Email o contraseña incorrectos' } } });
    await renderRouter('./src/app', { initialUrl: '/login' });
    await fireEvent.changeText(await screen.findByLabelText('Email'), 'ana@labelec.es');
    await fireEvent.changeText(screen.getByLabelText('Contraseña'), 'incorrecta');
    await fireEvent.press(screen.getByText('Entrar'));
    expect(await screen.findByRole('alert')).toHaveTextContent(/Email o contraseña incorrectos/);
    expect(screen).toHavePathname('/login');
  });

  it('el registro crea el alumno y entra en el calendario', async () => {
    simularApi({
      'POST /auth/register': { status: 201, json: tokenDe('ALUMNO') },
      'GET /turnos/semana': { json: semanaVacia },
    });
    await renderRouter('./src/app', { initialUrl: '/registro' });
    await fireEvent.changeText(await screen.findByLabelText('Nombre'), 'Ana');
    await fireEvent.changeText(screen.getByLabelText('Apellidos'), 'López');
    await fireEvent.changeText(screen.getByLabelText('Email'), 'ana@labelec.es');
    await fireEvent.changeText(screen.getByLabelText('Grupo'), 'ELEC1-A');
    await fireEvent.changeText(screen.getByLabelText('Contraseña'), 'Secreta123');
    await fireEvent.changeText(screen.getByLabelText('Repite la contraseña'), 'Secreta123');
    await fireEvent.press(screen.getByText('Crear cuenta'));
    await waitFor(() => expect(screen).toHavePathname('/'));
    expect(await screen.findByText(/Lunes/)).toBeOnTheScreen();
  });

  it('al iniciar sesión entra en el calendario de turnos', async () => {
    simularApi(backendBasico('ALUMNO'));
    await renderRouter('./src/app', { initialUrl: '/login' });
    await fireEvent.changeText(await screen.findByLabelText('Email'), 'alumno@labelec.es');
    await fireEvent.changeText(screen.getByLabelText('Contraseña'), 'secreto123');
    await fireEvent.press(screen.getByText('Entrar'));
    await waitFor(() => expect(screen).toHavePathname('/'));
    expect(await screen.findByText(/Lunes/)).toBeOnTheScreen();
  });

  it('el alumno no ve la pestaña de Gestión ni el botón de nuevo turno', async () => {
    await tokenStorage.guardar('token-ALUMNO');
    simularApi(backendBasico('ALUMNO'));
    await renderRouter('./src/app', { initialUrl: '/' });
    expect(await screen.findByText(/Lunes/)).toBeOnTheScreen();
    expect(screen.queryByText('Gestión')).toBeNull();
    expect(screen.queryByText('Nuevo turno')).toBeNull();
    expect(screen.getByText('Perfil')).toBeOnTheScreen();
  });

  it('el administrador ve la pestaña de Gestión y puede crear turnos', async () => {
    await tokenStorage.guardar('token-ADMIN');
    simularApi(backendBasico('ADMIN'));
    await renderRouter('./src/app', { initialUrl: '/' });
    expect(await screen.findByText('Nuevo turno')).toBeOnTheScreen();
    expect(screen.getByText('Gestión')).toBeOnTheScreen();
  });

  it('el profesor ve por defecto solo sus turnos', async () => {
    await tokenStorage.guardar('token-PROFESOR');
    const { peticiones } = simularApi(backendBasico('PROFESOR'));
    await renderRouter('./src/app', { initialUrl: '/' });
    expect(await screen.findByText('Mis turnos')).toBeOnTheScreen();
    const semana = peticiones.find((p) => p.ruta === '/turnos/semana');
    expect(semana?.query.get('profesor_id')).toBe('id-profesor');
  });

  it('si el token caduca durante el uso, vuelve al login', async () => {
    await tokenStorage.guardar('token-ALUMNO');
    simularApi(backendBasico('ALUMNO'));
    await renderRouter('./src/app', { initialUrl: '/' });
    expect(await screen.findByText(/Lunes/)).toBeOnTheScreen();

    simularApi({ 'GET /inventario/materiales': { status: 401, json: { detail: 'Token caducado' } } });
    await act(async () => {
      await api.get('/inventario/materiales').catch(() => undefined);
    });
    expect(await screen.findByText('Entrar')).toBeOnTheScreen();
  });
});
