import { Text, View } from 'react-native';

import type { Material, Turno } from '@/api/types';
import { hhmm } from '@/utils/fechas';
import { Estado, Fila, s, Tarjeta } from './ui';

/** Fila de la lista de inventario. */
export function MaterialItem({ material, onPress }: { material: Material; onPress?: () => void }) {
  return (
    <Tarjeta onPress={onPress} accessibilityLabel={material.nombre}>
      <View style={s.filaEntre}>
        <Text style={[s.texto, { fontWeight: '600', flex: 1 }]}>{material.nombre}</Text>
        <Estado valor={material.estado} />
      </View>
      <Text style={s.textoSuave}>
        {material.categoria} · {material.ubicacion}
      </Text>
      <Fila>
        <Text style={s.texto}>
          {material.disponible} / {material.cantidad} disponibles
        </Text>
        {material.defectuosos > 0 ? <Text style={s.textoSuave}>· {material.defectuosos} defectuosos</Text> : null}
        {material.prestados > 0 ? <Text style={s.textoSuave}>· {material.prestados} prestados</Text> : null}
      </Fila>
    </Tarjeta>
  );
}

/** Turno dentro del calendario semanal. */
export function TurnoItem({ turno, onPress, destacado }: { turno: Turno; onPress?: () => void; destacado?: boolean }) {
  return (
    <Tarjeta onPress={onPress} accessibilityLabel={`${turno.asignatura_nombre} ${hhmm(turno.hora_inicio)}`}
      style={destacado ? { borderLeftWidth: 4, borderLeftColor: '#4F8EF7' } : undefined}>
      <View style={s.filaEntre}>
        <Text style={[s.texto, { fontWeight: '700' }]}>
          {hhmm(turno.hora_inicio)} – {hhmm(turno.hora_fin)}
        </Text>
        {turno.puestos_ids.length > 0 ? <Text style={s.textoSuave}>{turno.puestos_ids.length} puestos</Text> : null}
      </View>
      <Text style={s.texto}>{turno.asignatura_nombre ?? turno.asignatura_id}</Text>
      <Text style={s.textoSuave}>
        Grupo {turno.grupo_nombre ?? '—'} · {turno.profesor_nombre ?? '—'}
      </Text>
    </Tarjeta>
  );
}
