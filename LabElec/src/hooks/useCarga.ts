import { useFocusEffect } from 'expo-router';
import { useCallback, useEffect, useRef, useState } from 'react';

import { mensajeError } from '@/api/client';

export interface Carga<T> {
  datos: T | undefined;
  cargando: boolean;
  error: string | null;
  recargar: () => Promise<void>;
}

/** Parámetros de una carga: valores simples, para poder compararlos por su JSON. */
export type ParametrosCarga = readonly (string | number | boolean | null | undefined)[];

/**
 * Carga datos con ``fn`` al entrar en la pantalla (y cada vez que vuelve a tener el foco),
 * y de nuevo cuando cambian ``deps``.
 */
export function useCarga<T>(fn: () => Promise<T>, deps: ParametrosCarga = []): Carga<T> {
  const [datos, setDatos] = useState<T>();
  const [cargando, setCargando] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const fnRef = useRef(fn);
  // Siempre la última ``fn`` (que cierra sobre los filtros actuales) sin reiniciar la carga.
  // Se declara antes que useFocusEffect, así que se actualiza antes de cargar.
  useEffect(() => {
    fnRef.current = fn;
  });

  const recargar = useCallback(async () => {
    setCargando(true);
    try {
      setDatos(await fnRef.current());
      setError(null);
    } catch (e) {
      setError(mensajeError(e));
    } finally {
      setCargando(false);
    }
  }, []);

  // ``clave`` cambia cuando cambian los parámetros: nueva callback y, por tanto, nueva carga.
  const clave = JSON.stringify(deps);
  useFocusEffect(
    useCallback(() => {
      void recargar();
      // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [recargar, clave]),
  );

  return { datos, cargando, error, recargar };
}
