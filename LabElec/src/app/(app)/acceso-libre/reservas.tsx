import { useMemo, useState } from 'react';
import { View } from 'react-native';

import { accesoLibreApi } from '@/api/accesoLibre';
import { puestosApi } from '@/api/puestos';
import type { EstadoReserva, Reserva } from '@/api/types';
import { useAuth } from '@/auth/AuthContext';
import { Permiso } from '@/auth/permisos';
import { Boton, Chips, Contenido, Dato, Estado, EstadoCarga, s, Tarjeta, Texto } from '@/components/ui';
import { useAccion } from '@/hooks/useAccion';
import { useCarga } from '@/hooks/useCarga';
import { confirmar } from '@/utils/dialogos';
import { hhmm, NOMBRE_DIA, textoFecha, textoFechaHora } from '@/utils/fechas';

/** R2 · Reservas: el alumno ve y cancela las suyas; el administrador, todas, y puede asignar puesto. */
export default function ReservasScreen() {
  const { puede } = useAuth();
  const gestor = puede(Permiso.RESERVAS_GESTIONAR_TODAS);
  const [estado, setEstado] = useState<EstadoReserva | null>('ACTIVA');
  const reservas = useCarga(() => accesoLibreApi.reservas({ estado: estado ?? undefined }), [estado]);
  const franjas = useCarga(() => accesoLibreApi.franjas({ incluir_inactivas: true }));
  const puestos = useCarga(() => puestosApi.listar());
  const franjaPorId = useMemo(() => new Map((franjas.datos ?? []).map((f) => [f.id, f])), [franjas.datos]);
  const codigoPuesto = useMemo(() => new Map((puestos.datos ?? []).map((p) => [p.id, p.codigo])), [puestos.datos]);

  return (
    <Contenido refrescando={reservas.cargando && reservas.datos !== undefined} alRefrescar={reservas.recargar}>
      <Chips<EstadoReserva>
        opciones={[{ valor: 'ACTIVA', etiqueta: 'Activas' }, { valor: 'CANCELADA', etiqueta: 'Canceladas' }]}
        valor={estado} onCambiar={setEstado} permitirNinguna />
      <EstadoCarga carga={reservas} vacio={(l) => (l.length ? null : 'No hay reservas')}>
        {(lista) =>
          [...lista]
            .sort((a, b) => a.fecha.localeCompare(b.fecha))
            .map((r) => {
              const f = franjaPorId.get(r.franja_id);
              return (
                <ReservaItem key={r.id} reserva={r} gestor={gestor} alCambiar={reservas.recargar}
                  franja={f ? `${NOMBRE_DIA[f.dia]} ${hhmm(f.hora_inicio)} – ${hhmm(f.hora_fin)}` : '—'}
                  puestos={puestos.datos?.map((p) => ({ valor: p.id, etiqueta: p.codigo })) ?? []}
                  codigoPuesto={r.puesto_id ? codigoPuesto.get(r.puesto_id) ?? r.puesto_id : null} />
              );
            })
        }
      </EstadoCarga>
    </Contenido>
  );
}

function ReservaItem({ reserva, franja, codigoPuesto, gestor, puestos, alCambiar }: {
  reserva: Reserva;
  franja: string;
  codigoPuesto: string | null;
  gestor: boolean;
  puestos: { valor: string; etiqueta: string }[];
  alCambiar: () => void;
}) {
  const cancelar = useAccion(accesoLibreApi.cancelar);
  const asignar = useAccion(accesoLibreApi.asignarPuesto);
  const [editando, setEditando] = useState(false);
  const activa = reserva.estado === 'ACTIVA';

  async function onCancelar() {
    if (!(await confirmar('Se liberará la plaza.', '¿Cancelar la reserva?', 'Cancelar reserva'))) return;
    if ((await cancelar.ejecutar(reserva.id)).ok) alCambiar();
  }

  async function onAsignar(puestoId: string | null) {
    if ((await asignar.ejecutar(reserva.id, puestoId)).ok) {
      setEditando(false);
      alCambiar();
    }
  }

  return (
    <Tarjeta>
      <View style={s.filaEntre}>
        <Texto style={{ fontWeight: '700' }}>{textoFecha(reserva.fecha)}</Texto>
        <Estado valor={reserva.estado} />
      </View>
      <Dato etiqueta="Franja" valor={franja} />
      <Dato etiqueta="Puesto" valor={codigoPuesto ?? 'Plaza sin puesto'} />
      {reserva.cancelada_en ? <Texto suave>Cancelada el {textoFechaHora(reserva.cancelada_en)}</Texto> : null}
      {activa ? (
        <View style={[s.fila, { flexWrap: 'wrap' }]}>
          <Boton titulo="Cancelar" variante="peligro" compacto onPress={onCancelar} cargando={cancelar.enCurso} />
          {gestor ? (
            <Boton titulo={editando ? 'Cerrar' : 'Asignar puesto'} variante="secundario" compacto
              onPress={() => setEditando(!editando)} />
          ) : null}
        </View>
      ) : null}
      {editando ? (
        <Chips etiqueta="Puesto (toca el actual para quitarlo)" opciones={puestos} valor={reserva.puesto_id}
          onCambiar={onAsignar} permitirNinguna />
      ) : null}
    </Tarjeta>
  );
}
