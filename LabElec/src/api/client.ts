/**
 * Cliente HTTP de la API. Añade el token, convierte JSON y traduce los errores
 * del backend ({"detail": ...}) a ApiError con un mensaje legible.
 */

export const API_URL: string = (process.env.EXPO_PUBLIC_API_URL ?? 'http://localhost:8000/services/v1').replace(/\/+$/, '');

export class ApiError extends Error {
  constructor(
    public readonly status: number,
    public readonly detalle: string,
  ) {
    super(detalle);
    this.name = 'ApiError';
  }
}

type Query = Record<string, string | number | boolean | null | undefined>;

interface Opciones {
  body?: unknown;
  form?: Record<string, string>;
  query?: Query;
}

/** Resume el ``detail`` del backend: texto, o lista de errores de validación (422). */
export function textoDetalle(detail: unknown, status: number): string {
  if (typeof detail === 'string') return detail;
  if (Array.isArray(detail)) {
    return detail
      .map((e: { loc?: unknown[]; msg?: string }) => {
        const campo = (e.loc ?? []).filter((p) => p !== 'body').join('.');
        return campo ? `${campo}: ${e.msg}` : (e.msg ?? 'Dato no válido');
      })
      .join('; ');
  }
  return `Error ${status}`;
}

/** Mensaje para mostrar al usuario a partir de cualquier error. */
export function mensajeError(e: unknown): string {
  if (e instanceof ApiError) return e.detalle;
  if (e instanceof Error) return e.message;
  return 'Error inesperado';
}

export function construirQuery(query?: Query): string {
  if (!query) return '';
  const partes = Object.entries(query)
    .filter(([, v]) => v !== undefined && v !== null && v !== '')
    .map(([k, v]) => `${encodeURIComponent(k)}=${encodeURIComponent(String(v))}`);
  return partes.length ? `?${partes.join('&')}` : '';
}

export class ApiClient {
  private token: string | null = null;
  /** Se llama ante un 401 con sesión iniciada (token caducado o revocado). */
  onNoAutorizado: (() => void) | null = null;

  constructor(private readonly baseUrl: string) {}

  setToken(token: string | null): void {
    this.token = token;
  }

  getToken(): string | null {
    return this.token;
  }

  get<T>(ruta: string, query?: Query) {
    return this.request<T>('GET', ruta, { query });
  }

  post<T>(ruta: string, body?: unknown) {
    return this.request<T>('POST', ruta, { body });
  }

  postForm<T>(ruta: string, form: Record<string, string>) {
    return this.request<T>('POST', ruta, { form });
  }

  patch<T>(ruta: string, body?: unknown) {
    return this.request<T>('PATCH', ruta, { body });
  }

  put<T>(ruta: string, body?: unknown) {
    return this.request<T>('PUT', ruta, { body });
  }

  del<T = void>(ruta: string) {
    return this.request<T>('DELETE', ruta, {});
  }

  async request<T>(metodo: string, ruta: string, { body, form, query }: Opciones): Promise<T> {
    const headers: Record<string, string> = { Accept: 'application/json' };
    let cuerpo: string | undefined;
    if (form) {
      headers['Content-Type'] = 'application/x-www-form-urlencoded';
      cuerpo = construirQuery(form).slice(1);
    } else if (body !== undefined) {
      headers['Content-Type'] = 'application/json';
      cuerpo = JSON.stringify(body);
    }
    const conToken = this.token !== null;
    if (this.token) headers.Authorization = `Bearer ${this.token}`;

    let res: Response;
    try {
      res = await fetch(`${this.baseUrl}${ruta}${construirQuery(query)}`, { method: metodo, headers, body: cuerpo });
    } catch {
      throw new ApiError(0, `No se puede conectar con el servidor (${this.baseUrl})`);
    }

    if (res.status === 204) return undefined as T;
    const texto = await res.text();
    let datos: unknown = undefined;
    if (texto) {
      try {
        datos = JSON.parse(texto);
      } catch {
        datos = texto;
      }
    }

    if (!res.ok) {
      const detalle = textoDetalle((datos as { detail?: unknown } | undefined)?.detail ?? datos, res.status);
      if (res.status === 401 && conToken) this.onNoAutorizado?.();
      throw new ApiError(res.status, detalle);
    }
    return datos as T;
  }
}

/** Instancia única que usa toda la app. */
export const api = new ApiClient(API_URL);
