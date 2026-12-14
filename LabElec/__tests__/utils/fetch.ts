/**
 * Simula el backend en los tests: cada regla responde a "MÉTODO /ruta" (sin el prefijo de la API).
 * Las peticiones quedan registradas para comprobar qué se envió.
 */
import { API_URL } from '@/api/client';

export interface Peticion {
  metodo: string;
  ruta: string;
  query: URLSearchParams;
  headers: Record<string, string>;
  body: string | undefined;
}

type Respuesta = { status?: number; json?: unknown } | ((p: Peticion) => { status?: number; json?: unknown });

export function simularApi(reglas: Record<string, Respuesta>) {
  const peticiones: Peticion[] = [];
  const mock = jest.fn(async (url: string, init: RequestInit = {}) => {
    const u = new URL(url);
    const ruta = u.pathname.replace(new URL(API_URL).pathname, '');
    const p: Peticion = {
      metodo: init.method ?? 'GET',
      ruta,
      query: u.searchParams,
      headers: (init.headers ?? {}) as Record<string, string>,
      body: init.body as string | undefined,
    };
    peticiones.push(p);
    const regla = reglas[`${p.metodo} ${ruta}`];
    if (!regla) return respuesta(404, { detail: `Sin simular: ${p.metodo} ${ruta}` });
    const r = typeof regla === 'function' ? regla(p) : regla;
    return respuesta(r.status ?? 200, r.json);
  });
  globalThis.fetch = mock as unknown as typeof fetch;
  return { peticiones, mock };
}

export function respuesta(status: number, json?: unknown): Response {
  const texto = json === undefined ? '' : JSON.stringify(json);
  return {
    ok: status >= 200 && status < 300,
    status,
    text: async () => texto,
    json: async () => json,
  } as Response;
}

export const usuarioDe = (rol: 'ADMIN' | 'PROFESOR' | 'ALUMNO', extra: object = {}) => ({
  id: `id-${rol.toLowerCase()}`,
  email: `${rol.toLowerCase()}@labelec.es`,
  nombre: rol === 'ALUMNO' ? 'Ana' : rol === 'PROFESOR' ? 'Pedro' : 'Admin',
  apellidos: 'Prueba',
  rol,
  activo: true,
  ...extra,
});

export const tokenDe = (rol: 'ADMIN' | 'PROFESOR' | 'ALUMNO') => ({
  access_token: `token-${rol}`,
  token_type: 'bearer',
  expires_in: 3600,
  usuario: usuarioDe(rol),
});
