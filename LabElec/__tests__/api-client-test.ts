import { API_URL, ApiClient, ApiError, construirQuery, mensajeError, textoDetalle } from '@/api/client';
import { simularApi } from './utils/fetch';

describe('construirQuery', () => {
  it('omite los valores vacíos y codifica el resto', () => {
    expect(construirQuery({ q: 'resistencia 1k', estado: undefined, categoria: null, vacio: '', n: 0 })).toBe(
      '?q=resistencia%201k&n=0',
    );
    expect(construirQuery({})).toBe('');
    expect(construirQuery()).toBe('');
  });
});

describe('textoDetalle', () => {
  it('devuelve el texto del backend tal cual', () => {
    expect(textoDetalle('El turno se solapa', 409)).toBe('El turno se solapa');
  });

  it('resume los errores de validación (422) por campo', () => {
    const detalle = [
      { loc: ['body', 'email'], msg: 'value is not a valid email address' },
      { loc: ['body', 'password'], msg: 'too short' },
    ];
    expect(textoDetalle(detalle, 422)).toBe('email: value is not a valid email address; password: too short');
  });

  it('sin detalle usa el código', () => {
    expect(textoDetalle(undefined, 500)).toBe('Error 500');
  });
});

describe('ApiClient', () => {
  const crear = () => new ApiClient(API_URL);

  it('envía JSON con el token y devuelve el cuerpo', async () => {
    const { peticiones } = simularApi({ 'POST /turnos': { status: 201, json: { id: 't1' } } });
    const api = crear();
    api.setToken('abc');
    await expect(api.post('/turnos', { dia: 'LUNES' })).resolves.toEqual({ id: 't1' });
    expect(peticiones[0].headers.Authorization).toBe('Bearer abc');
    expect(peticiones[0].headers['Content-Type']).toBe('application/json');
    expect(JSON.parse(peticiones[0].body!)).toEqual({ dia: 'LUNES' });
  });

  it('no envía Authorization sin token', async () => {
    const { peticiones } = simularApi({ 'GET /health': { json: { status: 'ok' } } });
    await crear().get('/health');
    expect(peticiones[0].headers.Authorization).toBeUndefined();
  });

  it('postForm envía el formulario OAuth2 codificado', async () => {
    const { peticiones } = simularApi({ 'POST /auth/token': { json: {} } });
    await crear().postForm('/auth/token', { username: 'a@labelec.es', password: 'x y' });
    expect(peticiones[0].headers['Content-Type']).toBe('application/x-www-form-urlencoded');
    expect(peticiones[0].body).toBe('username=a%40labelec.es&password=x%20y');
  });

  it('pasa los filtros como query', async () => {
    const { peticiones } = simularApi({ 'GET /inventario/materiales': { json: [] } });
    await crear().get('/inventario/materiales', { q: 'cable', estado: undefined });
    expect(peticiones[0].query.get('q')).toBe('cable');
    expect(peticiones[0].query.has('estado')).toBe(false);
  });

  it('un 204 devuelve undefined', async () => {
    simularApi({ 'DELETE /turnos/t1': { status: 204 } });
    await expect(crear().del('/turnos/t1')).resolves.toBeUndefined();
  });

  it('convierte los errores en ApiError con el detalle del backend', async () => {
    simularApi({ 'POST /turnos': { status: 409, json: { detail: 'El turno se solapa con el turno de X' } } });
    const error = await crear().post('/turnos', {}).catch((e: unknown) => e);
    expect(error).toBeInstanceOf(ApiError);
    expect((error as ApiError).status).toBe(409);
    expect(mensajeError(error)).toBe('El turno se solapa con el turno de X');
  });

  it('un 401 con sesión avisa para cerrarla; sin sesión (login fallido) no', async () => {
    simularApi({ 'GET /auth/me': { status: 401, json: { detail: 'Token caducado' } } });
    const api = crear();
    const aviso = jest.fn();
    api.onNoAutorizado = aviso;

    await expect(api.get('/auth/me')).rejects.toThrow('Token caducado');
    expect(aviso).not.toHaveBeenCalled();

    api.setToken('caducado');
    await expect(api.get('/auth/me')).rejects.toThrow('Token caducado');
    expect(aviso).toHaveBeenCalledTimes(1);
  });

  it('sin conexión da un mensaje claro con la URL del servidor', async () => {
    globalThis.fetch = jest.fn(async () => {
      throw new TypeError('Network request failed');
    }) as unknown as typeof fetch;
    const error = (await crear().get('/health').catch((e: unknown) => e)) as ApiError;
    expect(error.status).toBe(0);
    expect(error.detalle).toContain(API_URL);
  });
});
