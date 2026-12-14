import { useMemo, useState } from 'react';
import { View } from 'react-native';

import { inventarioApi } from '@/api/inventario';
import type { EstadoReporte, ReporteDefecto } from '@/api/types';
import { useAuth } from '@/auth/AuthContext';
import { Permiso } from '@/auth/permisos';
import { Boton, Chips, Contenido, Estado, EstadoCarga, Fila, s, Tarjeta, Texto } from '@/components/ui';
import { useAccion } from '@/hooks/useAccion';
import { useCarga } from '@/hooks/useCarga';
import { textoFechaHora } from '@/utils/fechas';

/** R3 · Reportes de material defectuoso enviados por alumnos y profesores; el responsable los confirma o descarta. */
export default function ReportesScreen() {
  const { puede } = useAuth();
  const resuelve = puede(Permiso.INVENTARIO_GESTIONAR);
  const [estado, setEstado] = useState<EstadoReporte | null>('PENDIENTE');
  const reportes = useCarga(() => inventarioApi.reportes(estado ?? undefined), [estado]);
  const materiales = useCarga(() => inventarioApi.materiales({ incluir_bajas: true }));
  const material = useMemo(() => new Map((materiales.datos ?? []).map((m) => [m.id, m.nombre])), [materiales.datos]);

  return (
    <Contenido refrescando={reportes.cargando && reportes.datos !== undefined} alRefrescar={reportes.recargar}>
      <Chips<EstadoReporte>
        opciones={[
          { valor: 'PENDIENTE', etiqueta: 'Pendientes' },
          { valor: 'CONFIRMADO', etiqueta: 'Confirmados' },
          { valor: 'DESCARTADO', etiqueta: 'Descartados' },
        ]}
        valor={estado} onCambiar={setEstado} permitirNinguna />
      <EstadoCarga carga={reportes} vacio={(l) => (l.length ? null : 'No hay reportes')}>
        {(lista) =>
          lista.map((r) => (
            <ReporteItem key={r.id} reporte={r} material={material.get(r.material_id) ?? r.material_id}
              resuelve={resuelve} alResolver={reportes.recargar} />
          ))
        }
      </EstadoCarga>
    </Contenido>
  );
}

function ReporteItem({ reporte: r, material, resuelve, alResolver }: {
  reporte: ReporteDefecto;
  material: string;
  resuelve: boolean;
  alResolver: () => void;
}) {
  const resolver = useAccion(inventarioApi.resolverReporte);
  async function onResolver(confirmar: boolean) {
    if ((await resolver.ejecutar(r.id, confirmar)).ok) alResolver();
  }
  return (
    <Tarjeta>
      <View style={s.filaEntre}>
        <Texto style={{ fontWeight: '700', flex: 1 }}>{r.cantidad} × {material}</Texto>
        <Estado valor={r.estado} />
      </View>
      <Texto>{r.descripcion}</Texto>
      <Texto suave>{textoFechaHora(r.creado_en)}</Texto>
      {resuelve && r.estado === 'PENDIENTE' ? (
        <Fila>
          <Boton titulo="Confirmar (marca defectuoso)" compacto onPress={() => onResolver(true)} cargando={resolver.enCurso} />
          <Boton titulo="Descartar" variante="texto" compacto onPress={() => onResolver(false)} />
        </Fila>
      ) : null}
    </Tarjeta>
  );
}
