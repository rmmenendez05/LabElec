import { useCallback, useEffect, useRef, useState } from 'react';

import { mensajeError } from '@/api/client';
import { notificar } from '@/utils/dialogos';

export type Resultado<R> = { ok: true; valor: R } | { ok: false; valor?: undefined };

export interface Accion<A extends unknown[], R> {
  /** ``ok`` indica si salió bien; si falló, el error ya se ha mostrado. */
  ejecutar: (...args: A) => Promise<Resultado<R>>;
  enCurso: boolean;
  error: string | null;
}

/**
 * Envoltorio para crear, editar o borrar: marca ``enCurso`` (para deshabilitar botones)
 * y muestra el mensaje de error del backend.
 */
export function useAccion<A extends unknown[], R>(
  fn: (...args: A) => Promise<R>,
  { avisarError = true }: { avisarError?: boolean } = {},
): Accion<A, R> {
  const [enCurso, setEnCurso] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const fnRef = useRef(fn);
  useEffect(() => {
    fnRef.current = fn;
  });

  const ejecutar = useCallback(
    async (...args: A): Promise<Resultado<R>> => {
      setEnCurso(true);
      setError(null);
      try {
        return { ok: true, valor: await fnRef.current(...args) };
      } catch (e) {
        const m = mensajeError(e);
        setError(m);
        if (avisarError) notificar(m, 'No se pudo completar');
        return { ok: false };
      } finally {
        setEnCurso(false);
      }
    },
    [avisarError],
  );

  return { ejecutar, enCurso, error };
}
