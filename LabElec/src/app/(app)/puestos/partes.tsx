import { router } from 'expo-router';
import { useMemo, useState } from 'react';
import { View } from 'react-native';

import { puestosApi } from '@/api/puestos';
import type { EstadoParte } from '@/api/types';
import { Chips, Contenido, Estado, EstadoCarga, Fila, s, Tarjeta, Texto } from '@/components/ui';
import { useCarga } from '@/hooks/useCarga';
import { textoFechaHora } from '@/utils/fechas';

/** R4 · Partes de incidente. Se abren desde la ficha de un puesto. */
export default function PartesScreen() {
  const [estado, setEstado] = useState<EstadoParte | null>(null);
  const partes = useCarga(() => puestosApi.partes({ estado: estado ?? undefined }), [estado]);
  const puestos = useCarga(() => puestosApi.listar());
  const codigo = useMemo(() => new Map((puestos.datos ?? []).map((p) => [p.id, p.codigo])), [puestos.datos]);

  return (
    <Contenido refrescando={partes.cargando && partes.datos !== undefined} alRefrescar={partes.recargar}>
      <Texto suave>Para abrir un parte, entra en el puesto desde el mapa.</Texto>
      <Chips<EstadoParte>
        opciones={[
          { valor: 'ABIERTO', etiqueta: 'Abiertos' },
          { valor: 'EN_REPARACION', etiqueta: 'En reparación' },
          { valor: 'CERRADO', etiqueta: 'Cerrados' },
        ]}
        valor={estado} onCambiar={setEstado} permitirNinguna />
      <EstadoCarga carga={partes} vacio={(l) => (l.length ? null : 'No hay partes')}>
        {(lista) =>
          lista.map((p) => (
            <Tarjeta key={p.id} accessibilityLabel={p.titulo}
              onPress={() => router.push({ pathname: '/puestos/parte/[id]', params: { id: p.id } })}>
              <View style={s.filaEntre}>
                <Texto style={{ fontWeight: '700', flex: 1 }}>{p.titulo}</Texto>
                <Estado valor={p.estado} />
              </View>
              <Fila>
                <Texto suave>Puesto {codigo.get(p.puesto_id) ?? '?'} · {textoFechaHora(p.abierto_en)}</Texto>
                <Estado valor={p.prioridad} />
              </Fila>
            </Tarjeta>
          ))
        }
      </EstadoCarga>
    </Contenido>
  );
}
