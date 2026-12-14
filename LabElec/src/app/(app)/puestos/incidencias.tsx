import { router } from 'expo-router';
import { useMemo, useState } from 'react';
import { View } from 'react-native';

import { puestosApi } from '@/api/puestos';
import type { EstadoIncidencia, Incidencia } from '@/api/types';
import { useAuth } from '@/auth/AuthContext';
import { Permiso } from '@/auth/permisos';
import { Boton, Chips, Contenido, Estado, EstadoCarga, Fila, s, Tarjeta, Texto } from '@/components/ui';
import { useAccion } from '@/hooks/useAccion';
import { useCarga } from '@/hooks/useCarga';
import { textoFechaHora } from '@/utils/fechas';

const ESTADOS: { valor: EstadoIncidencia; etiqueta: string }[] = [
  { valor: 'NOTIFICADA', etiqueta: 'Notificadas' },
  { valor: 'EN_PARTE', etiqueta: 'En parte' },
  { valor: 'RESUELTA', etiqueta: 'Resueltas' },
  { valor: 'DESCARTADA', etiqueta: 'Descartadas' },
];

/** R4 · Incidencias notificadas (el alumno ve solo las suyas). Para notificar, abre el puesto en el mapa. */
export default function IncidenciasScreen() {
  const { puede } = useAuth();
  const [estado, setEstado] = useState<EstadoIncidencia | null>('NOTIFICADA');
  const incidencias = useCarga(() => puestosApi.incidencias({ estado: estado ?? undefined }), [estado]);
  const puestos = useCarga(() => puestosApi.listar());
  const codigo = useMemo(() => new Map((puestos.datos ?? []).map((p) => [p.id, p.codigo])), [puestos.datos]);

  return (
    <Contenido refrescando={incidencias.cargando && incidencias.datos !== undefined} alRefrescar={incidencias.recargar}>
      <Texto suave>Para notificar una incidencia, toca el puesto en el mapa.</Texto>
      <Chips opciones={ESTADOS} valor={estado} onCambiar={setEstado} permitirNinguna />
      <EstadoCarga carga={incidencias} vacio={(l) => (l.length ? null : 'No hay incidencias')}>
        {(lista) =>
          lista.map((i) => (
            <IncidenciaItem key={i.id} incidencia={i} codigo={codigo.get(i.puesto_id) ?? '?'}
              descarta={puede(Permiso.PARTES_GESTIONAR)} alCambiar={incidencias.recargar} />
          ))
        }
      </EstadoCarga>
    </Contenido>
  );
}

function IncidenciaItem({ incidencia: i, codigo, descarta, alCambiar }: {
  incidencia: Incidencia;
  codigo: string;
  descarta: boolean;
  alCambiar: () => void;
}) {
  const descartar = useAccion(puestosApi.descartarIncidencia);
  return (
    <Tarjeta onPress={() => router.push({ pathname: '/puestos/[id]', params: { id: i.puesto_id } })}
      accessibilityLabel={`Incidencia del puesto ${codigo}`}>
      <View style={s.filaEntre}>
        <Texto style={{ fontWeight: '700' }}>Puesto {codigo}</Texto>
        <Estado valor={i.estado} />
      </View>
      <Texto>{i.descripcion}</Texto>
      <Texto suave>{textoFechaHora(i.creada_en)}</Texto>
      {descarta && i.estado === 'NOTIFICADA' ? (
        <Fila>
          <Boton titulo="Descartar" variante="texto" compacto cargando={descartar.enCurso}
            onPress={async () => {
              if ((await descartar.ejecutar(i.id)).ok) alCambiar();
            }} />
        </Fila>
      ) : null}
    </Tarjeta>
  );
}
