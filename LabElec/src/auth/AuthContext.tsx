import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from 'react';

import { authApi } from '@/api/auth';
import { api } from '@/api/client';
import type { RegistroAlumno, UsuarioPublico } from '@/api/types';
import { tienePermiso, type Permiso } from './permisos';
import { tokenStorage } from './tokenStorage';

export interface AuthContextValue {
  usuario: UsuarioPublico | null;
  token: string | null;
  /** true mientras se restaura la sesión al arrancar. */
  cargando: boolean;
  login: (email: string, password: string) => Promise<void>;
  registrar: (datos: RegistroAlumno) => Promise<void>;
  logout: () => Promise<void>;
  refrescarUsuario: () => Promise<void>;
  puede: (p: Permiso) => boolean;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [usuario, setUsuario] = useState<UsuarioPublico | null>(null);
  const [token, setToken] = useState<string | null>(null);
  const [cargando, setCargando] = useState(true);

  /** Olvida la sesión en local (sin llamar al backend). */
  const limpiar = useCallback(async () => {
    api.setToken(null);
    setToken(null);
    setUsuario(null);
    await tokenStorage.borrar();
  }, []);

  const iniciar = useCallback(async (nuevoToken: string, nuevoUsuario: UsuarioPublico) => {
    await tokenStorage.guardar(nuevoToken);
    api.setToken(nuevoToken);
    setToken(nuevoToken);
    setUsuario(nuevoUsuario);
  }, []);

  // Un 401 en cualquier petición (token caducado o revocado) cierra la sesión.
  useEffect(() => {
    api.onNoAutorizado = () => {
      void limpiar();
    };
    return () => {
      api.onNoAutorizado = null;
    };
  }, [limpiar]);

  // Restaurar la sesión guardada al arrancar.
  useEffect(() => {
    let activo = true;
    (async () => {
      try {
        const guardado = await tokenStorage.leer();
        if (!guardado) return;
        api.setToken(guardado);
        const yo = await authApi.me();
        if (activo) {
          setToken(guardado);
          setUsuario(yo);
        }
      } catch {
        // Token caducado, cuenta desactivada o sin conexión: se vuelve al login.
        await limpiar();
      } finally {
        if (activo) setCargando(false);
      }
    })();
    return () => {
      activo = false;
    };
  }, [limpiar]);

  const login = useCallback(
    async (email: string, password: string) => {
      const r = await authApi.login(email.trim(), password);
      await iniciar(r.access_token, r.usuario);
    },
    [iniciar],
  );

  const registrar = useCallback(
    async (datos: RegistroAlumno) => {
      const r = await authApi.registrar(datos);
      await iniciar(r.access_token, r.usuario);
    },
    [iniciar],
  );

  const logout = useCallback(async () => {
    try {
      if (api.getToken()) await authApi.logout(); // revoca el jti en el backend
    } catch {
      // Si falla (sin red, ya caducado…) se cierra igualmente en local.
    }
    await limpiar();
  }, [limpiar]);

  const refrescarUsuario = useCallback(async () => {
    setUsuario(await authApi.me());
  }, []);

  const puede = useCallback((p: Permiso) => tienePermiso(usuario?.rol, p), [usuario]);

  const valor = useMemo<AuthContextValue>(
    () => ({ usuario, token, cargando, login, registrar, logout, refrescarUsuario, puede }),
    [usuario, token, cargando, login, registrar, logout, refrescarUsuario, puede],
  );

  return <AuthContext.Provider value={valor}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth debe usarse dentro de <AuthProvider>');
  return ctx;
}

/** Usuario actual en pantallas que solo existen con sesión. */
export function useUsuario(): UsuarioPublico {
  const { usuario } = useAuth();
  if (!usuario) throw new Error('No hay sesión');
  return usuario;
}
