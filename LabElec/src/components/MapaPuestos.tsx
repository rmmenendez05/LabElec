import { Pressable, StyleSheet, Text, View } from 'react-native';

import type { EstadoPuesto, PuestoEnMapa } from '@/api/types';
import { colores, colorEstado, espacio, radio, texto, textoEnum } from '@/theme';

const ESTADOS: EstadoPuesto[] = ['LIBRE', 'OCUPADO', 'RESERVADO', 'AVERIADO'];

/** Cuadrícula del laboratorio: cada puesto en su fila y columna, coloreado por su estado actual. */
export function MapaPuestos({ puestos, onPulsar }: { puestos: PuestoEnMapa[]; onPulsar?: (p: PuestoEnMapa) => void }) {
  const filas = Math.max(0, ...puestos.map((p) => p.puesto.fila + 1));
  const columnas = Math.max(0, ...puestos.map((p) => p.puesto.columna + 1));
  const porPosicion = new Map(puestos.map((p) => [`${p.puesto.fila}-${p.puesto.columna}`, p]));

  return (
    <View style={s.mapa}>
      {Array.from({ length: filas }, (_, f) => (
        <View key={f} style={s.fila}>
          {Array.from({ length: columnas }, (_, c) => {
            const p = porPosicion.get(`${f}-${c}`);
            if (!p) return <View key={c} style={[s.celda, s.hueco]} />;
            const color = colorEstado(p.estado_actual);
            return (
              <Pressable
                key={p.puesto.id}
                testID={`puesto-${p.puesto.codigo}`}
                accessibilityRole="button"
                accessibilityLabel={`Puesto ${p.puesto.codigo}: ${textoEnum(p.estado_actual)}`}
                onPress={onPulsar ? () => onPulsar(p) : undefined}
                style={({ pressed }) => [s.celda, { borderColor: color, backgroundColor: `${color}33` }, pressed && { opacity: 0.6 }]}>
                <Text style={s.codigo}>{p.puesto.codigo}</Text>
                <Text style={[s.estado, { color }]} numberOfLines={1}>
                  {textoEnum(p.estado_actual)}
                </Text>
              </Pressable>
            );
          })}
        </View>
      ))}
    </View>
  );
}

export function LeyendaPuestos({ puestos }: { puestos?: PuestoEnMapa[] }) {
  return (
    <View style={s.leyenda}>
      {ESTADOS.map((e) => {
        const n = puestos?.filter((p) => p.estado_actual === e).length;
        return (
          <View key={e} style={s.leyendaItem}>
            <View style={[s.punto, { backgroundColor: colorEstado(e) }]} />
            <Text style={s.leyendaTexto}>
              {textoEnum(e)}
              {n !== undefined ? ` (${n})` : ''}
            </Text>
          </View>
        );
      })}
    </View>
  );
}

const s = StyleSheet.create({
  mapa: { gap: espacio.s },
  fila: { flexDirection: 'row', gap: espacio.s },
  celda: {
    flex: 1,
    minWidth: 56,
    aspectRatio: 1,
    maxHeight: 96,
    borderRadius: radio.m,
    borderWidth: 2,
    alignItems: 'center',
    justifyContent: 'center',
    padding: espacio.xs,
  },
  hueco: { borderColor: 'transparent' },
  codigo: { color: colores.texto, fontWeight: '700', fontSize: texto.normal },
  estado: { fontSize: 10, fontWeight: '600' },
  leyenda: { flexDirection: 'row', flexWrap: 'wrap', gap: espacio.m },
  leyendaItem: { flexDirection: 'row', alignItems: 'center', gap: espacio.xs },
  punto: { width: 10, height: 10, borderRadius: 5 },
  leyendaTexto: { color: colores.textoSuave, fontSize: texto.pequeño },
});
