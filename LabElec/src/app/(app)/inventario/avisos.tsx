import { router } from 'expo-router';
import { useMemo } from 'react';

import { inventarioApi } from '@/api/inventario';
import { turnosApi } from '@/api/turnos';
import type { MotivoAviso } from '@/api/types';
import { MaterialItem } from '@/components/items';
import { Contenido, Estado, EstadoCarga, Fila, Texto } from '@/components/ui';
import { useCarga } from '@/hooks/useCarga';

const MOTIVO: Record<MotivoAviso, string> = {
  AGOTADO: 'Agotado',
  STOCK_BAJO: 'Stock bajo',
  INSUFICIENTE_PARA_ASIGNATURA: 'No llega para una asignatura',
};

/** R3 · Avisos de stock bajo, agotado o insuficiente para lo que piden las asignaturas. */
export default function AvisosScreen() {
  const avisos = useCarga(() => inventarioApi.avisos());
  const asignaturas = useCarga(() => turnosApi.asignaturas());
  const nombre = useMemo(() => new Map((asignaturas.datos ?? []).map((a) => [a.id, a.nombre])), [asignaturas.datos]);

  return (
    <Contenido refrescando={avisos.cargando && avisos.datos !== undefined} alRefrescar={avisos.recargar}>
      <EstadoCarga carga={avisos} vacio={(l) => (l.length ? null : 'Todo el material tiene stock suficiente')}>
        {(lista) =>
          lista.map((a) => (
            <Fila key={a.material.id} style={{ flexDirection: 'column', alignItems: 'stretch', gap: 4 }}>
              <MaterialItem material={a.material}
                onPress={() => router.push({ pathname: '/inventario/[id]', params: { id: a.material.id } })} />
              <Fila style={{ flexWrap: 'wrap' }}>
                {a.motivos.map((m) => (
                  <Estado key={m} valor={m === 'INSUFICIENTE_PARA_ASIGNATURA' ? 'STOCK_BAJO' : m} texto={MOTIVO[m]} />
                ))}
              </Fila>
              {a.asignaturas.length ? (
                <Texto suave>Necesario en: {a.asignaturas.map((id) => nombre.get(id) ?? id).join(', ')}</Texto>
              ) : null}
            </Fila>
          ))
        }
      </EstadoCarga>
    </Contenido>
  );
}
