import { Ionicons } from '@expo/vector-icons';
import type { ComponentProps, ReactNode } from 'react';
import {
  ActivityIndicator,
  Pressable,
  RefreshControl,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  View,
  type StyleProp,
  type TextInputProps,
  type ViewStyle,
} from 'react-native';

import { colores, colorEstado, espacio, radio, texto, textoEnum } from '@/theme';

type Icono = ComponentProps<typeof Ionicons>['name'];

// ---------------------------------------------------------------------- texto
export function Titulo({ children }: { children: ReactNode }) {
  return <Text style={s.titulo}>{children}</Text>;
}

export function Texto({ children, suave, style }: { children: ReactNode; suave?: boolean; style?: object }) {
  return <Text style={[s.texto, suave && s.textoSuave, style]}>{children}</Text>;
}

// --------------------------------------------------------------- contenedores
export function Tarjeta({ children, onPress, style, accessibilityLabel }: {
  children: ReactNode;
  onPress?: () => void;
  style?: StyleProp<ViewStyle>;
  accessibilityLabel?: string;
}) {
  if (!onPress) return <View style={[s.tarjeta, style]}>{children}</View>;
  return (
    <Pressable
      onPress={onPress}
      accessibilityRole="button"
      accessibilityLabel={accessibilityLabel}
      style={({ pressed }) => [s.tarjeta, pressed && s.presionado, style]}>
      {children}
    </Pressable>
  );
}

export function Seccion({ titulo, children, accion }: { titulo: string; children: ReactNode; accion?: ReactNode }) {
  return (
    <View style={s.seccion}>
      <View style={s.filaEntre}>
        <Text style={s.seccionTitulo}>{titulo}</Text>
        {accion}
      </View>
      {children}
    </View>
  );
}

/** Fila «etiqueta: valor» para fichas de detalle. */
export function Dato({ etiqueta, valor }: { etiqueta: string; valor: ReactNode }) {
  return (
    <View style={s.dato}>
      <Text style={s.textoSuave}>{etiqueta}</Text>
      {typeof valor === 'string' || typeof valor === 'number' ? <Text style={s.texto}>{valor}</Text> : valor}
    </View>
  );
}

export function Fila({ children, style }: { children: ReactNode; style?: StyleProp<ViewStyle> }) {
  return <View style={[s.fila, style]}>{children}</View>;
}

/** Contenido desplazable con márgenes; ``alRefrescar`` añade «tirar para recargar». */
export function Contenido({ children, refrescando = false, alRefrescar }: {
  children: ReactNode;
  refrescando?: boolean;
  alRefrescar?: () => void;
}) {
  return (
    <ScrollView
      style={s.pantalla}
      contentContainerStyle={s.contenido}
      keyboardShouldPersistTaps="handled"
      refreshControl={
        alRefrescar ? <RefreshControl refreshing={refrescando} onRefresh={alRefrescar} tintColor={colores.primario} /> : undefined
      }>
      {children}
    </ScrollView>
  );
}

// ------------------------------------------------------------------- botones
type Variante = 'primario' | 'secundario' | 'peligro' | 'texto';

export function Boton({ titulo, onPress, variante = 'primario', cargando, deshabilitado, icono, compacto }: {
  titulo: string;
  onPress: () => void;
  variante?: Variante;
  cargando?: boolean;
  deshabilitado?: boolean;
  icono?: Icono;
  compacto?: boolean;
}) {
  const inactivo = deshabilitado || cargando;
  const colorTexto = variante === 'secundario' || variante === 'texto' ? colores.primario : '#fff';
  return (
    <Pressable
      onPress={onPress}
      disabled={inactivo}
      accessibilityRole="button"
      accessibilityLabel={titulo}
      accessibilityState={{ disabled: !!inactivo, busy: !!cargando }}
      style={({ pressed }) => [
        s.boton,
        compacto && s.botonCompacto,
        s[`boton_${variante}`],
        pressed && s.presionado,
        inactivo && s.inactivo,
      ]}>
      {cargando ? (
        <ActivityIndicator color={colorTexto} />
      ) : (
        <View style={s.fila}>
          {icono && <Ionicons name={icono} size={18} color={colorTexto} style={{ marginRight: espacio.s }} />}
          <Text style={[s.botonTexto, { color: colorTexto }]}>{titulo}</Text>
        </View>
      )}
    </Pressable>
  );
}

// ------------------------------------------------------------------- campos
export function Campo({ etiqueta, error, ...props }: TextInputProps & { etiqueta: string; error?: string | null }) {
  return (
    <View style={s.campo}>
      <Text style={s.campoEtiqueta}>{etiqueta}</Text>
      <TextInput
        placeholderTextColor={colores.textoSuave}
        accessibilityLabel={etiqueta}
        {...props}
        style={[s.input, error ? s.inputError : null, props.multiline && s.inputMultilinea]}
      />
      {error ? <Text style={s.error}>{error}</Text> : null}
    </View>
  );
}

export interface Opcion<T extends string> {
  valor: T;
  etiqueta: string;
}

/** Selector de una opción (o ninguna, con ``permitirNinguna``) mediante chips. */
export function Chips<T extends string>({ opciones, valor, onCambiar, permitirNinguna, etiqueta }: {
  opciones: Opcion<T>[];
  valor: T | null | undefined;
  onCambiar: (v: T | null) => void;
  permitirNinguna?: boolean;
  etiqueta?: string;
}) {
  return (
    <View style={s.campo}>
      {etiqueta ? <Text style={s.campoEtiqueta}>{etiqueta}</Text> : null}
      <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={s.chips}>
        {opciones.map((o) => {
          const activo = o.valor === valor;
          return (
            <Pressable
              key={o.valor}
              accessibilityRole="button"
              accessibilityState={{ selected: activo }}
              onPress={() => onCambiar(activo && permitirNinguna ? null : o.valor)}
              style={[s.chip, activo && s.chipActivo]}>
              <Text style={[s.chipTexto, activo && s.chipTextoActivo]}>{o.etiqueta}</Text>
            </Pressable>
          );
        })}
      </ScrollView>
    </View>
  );
}

/** Selección múltiple con chips (p. ej. puestos de un turno). */
export function ChipsMultiples({ opciones, valores, onCambiar, etiqueta }: {
  opciones: Opcion<string>[];
  valores: string[];
  onCambiar: (v: string[]) => void;
  etiqueta?: string;
}) {
  return (
    <View style={s.campo}>
      {etiqueta ? <Text style={s.campoEtiqueta}>{etiqueta}</Text> : null}
      <View style={[s.chips, { flexWrap: 'wrap' }]}>
        {opciones.map((o) => {
          const activo = valores.includes(o.valor);
          return (
            <Pressable
              key={o.valor}
              accessibilityRole="checkbox"
              accessibilityState={{ checked: activo }}
              onPress={() => onCambiar(activo ? valores.filter((v) => v !== o.valor) : [...valores, o.valor])}
              style={[s.chip, activo && s.chipActivo]}>
              <Text style={[s.chipTexto, activo && s.chipTextoActivo]}>{o.etiqueta}</Text>
            </Pressable>
          );
        })}
      </View>
    </View>
  );
}

// ------------------------------------------------------------------ estados
/** Etiqueta de color para un estado del backend (LIBRE, AGOTADO, ABIERTO…). */
export function Estado({ valor, texto: textoPropio }: { valor: string; texto?: string }) {
  const color = colorEstado(valor);
  return (
    <View style={[s.etiqueta, { borderColor: color, backgroundColor: `${color}22` }]} testID={`estado-${valor}`}>
      <Text style={[s.etiquetaTexto, { color }]}>{textoPropio ?? textoEnum(valor)}</Text>
    </View>
  );
}

export function Cargando() {
  return (
    <View style={s.centro}>
      <ActivityIndicator color={colores.primario} size="large" />
    </View>
  );
}

export function Aviso({ mensaje, onReintentar }: { mensaje: string; onReintentar?: () => void }) {
  return (
    <View style={s.aviso}>
      <Ionicons name="alert-circle" size={20} color={colores.peligro} />
      <Text style={[s.texto, { flex: 1 }]} accessibilityRole="alert" accessibilityLiveRegion="polite">
        {mensaje}
      </Text>
      {onReintentar ? <Boton titulo="Reintentar" variante="texto" compacto onPress={onReintentar} /> : null}
    </View>
  );
}

export function Vacio({ mensaje, icono = 'file-tray-outline' }: { mensaje: string; icono?: Icono }) {
  return (
    <View style={s.vacio}>
      <Ionicons name={icono} size={36} color={colores.textoSuave} />
      <Text style={[s.textoSuave, { textAlign: 'center' }]}>{mensaje}</Text>
    </View>
  );
}

/**
 * Muestra cargando / error / vacío de una carga, o el contenido.
 * Solo muestra el indicador si todavía no hay datos (al recargar se mantiene la lista).
 */
export function EstadoCarga<T>({ carga, vacio, children }: {
  carga: { datos: T | undefined; cargando: boolean; error: string | null; recargar: () => void };
  vacio?: (d: T) => string | null;
  children: (d: T) => ReactNode;
}) {
  if (carga.datos === undefined) {
    if (carga.error) return <Aviso mensaje={carga.error} onReintentar={carga.recargar} />;
    return <Cargando />;
  }
  const msgVacio = vacio?.(carga.datos);
  return (
    <>
      {carga.error ? <Aviso mensaje={carga.error} onReintentar={carga.recargar} /> : null}
      {msgVacio ? <Vacio mensaje={msgVacio} /> : children(carga.datos)}
    </>
  );
}

// -------------------------------------------------------------------- estilos
export const s = StyleSheet.create({
  pantalla: { flex: 1, backgroundColor: colores.fondo },
  contenido: { padding: espacio.l, gap: espacio.m, paddingBottom: espacio.xl * 2 },
  titulo: { color: colores.texto, fontSize: texto.titulo, fontWeight: '700' },
  texto: { color: colores.texto, fontSize: texto.normal },
  textoSuave: { color: colores.textoSuave, fontSize: texto.pequeño + 1 },
  tarjeta: {
    backgroundColor: colores.superficie,
    borderRadius: radio.m,
    borderWidth: StyleSheet.hairlineWidth,
    borderColor: colores.borde,
    padding: espacio.m,
    gap: espacio.xs,
  },
  presionado: { opacity: 0.7 },
  inactivo: { opacity: 0.45 },
  seccion: { gap: espacio.s, marginTop: espacio.s },
  seccionTitulo: { color: colores.textoSuave, fontSize: texto.pequeño, fontWeight: '700', letterSpacing: 1, textTransform: 'uppercase' },
  fila: { flexDirection: 'row', alignItems: 'center', gap: espacio.s },
  filaEntre: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', gap: espacio.s },
  dato: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', paddingVertical: espacio.xs, gap: espacio.m },
  boton: { minHeight: 46, borderRadius: radio.m, paddingHorizontal: espacio.l, alignItems: 'center', justifyContent: 'center' },
  botonCompacto: { minHeight: 34, paddingHorizontal: espacio.m },
  boton_primario: { backgroundColor: colores.primario },
  boton_secundario: { borderWidth: 1, borderColor: colores.primario },
  boton_peligro: { backgroundColor: colores.peligro },
  boton_texto: {},
  botonTexto: { fontSize: texto.normal, fontWeight: '600' },
  campo: { gap: espacio.xs },
  campoEtiqueta: { color: colores.textoSuave, fontSize: texto.pequeño + 1 },
  input: {
    backgroundColor: colores.superficie2,
    color: colores.texto,
    borderRadius: radio.s,
    borderWidth: 1,
    borderColor: colores.borde,
    paddingHorizontal: espacio.m,
    paddingVertical: espacio.s + 2,
    fontSize: texto.normal,
  },
  inputMultilinea: { minHeight: 80, textAlignVertical: 'top' },
  inputError: { borderColor: colores.peligro },
  error: { color: colores.peligro, fontSize: texto.pequeño },
  chips: { flexDirection: 'row', gap: espacio.s, paddingVertical: espacio.xs },
  chip: {
    paddingHorizontal: espacio.m,
    paddingVertical: espacio.s,
    borderRadius: radio.l,
    borderWidth: 1,
    borderColor: colores.borde,
    backgroundColor: colores.superficie,
  },
  chipActivo: { borderColor: colores.primario, backgroundColor: `${colores.primario}33` },
  chipTexto: { color: colores.textoSuave, fontSize: texto.pequeño + 1 },
  chipTextoActivo: { color: colores.texto, fontWeight: '600' },
  etiqueta: { borderWidth: 1, borderRadius: radio.s, paddingHorizontal: espacio.s, paddingVertical: 2, alignSelf: 'flex-start' },
  etiquetaTexto: { fontSize: texto.pequeño, fontWeight: '700' },
  centro: { padding: espacio.xl, alignItems: 'center', justifyContent: 'center' },
  aviso: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: espacio.s,
    padding: espacio.m,
    borderRadius: radio.m,
    borderWidth: 1,
    borderColor: colores.peligro,
    backgroundColor: `${colores.peligro}1A`,
  },
  vacio: { alignItems: 'center', gap: espacio.s, padding: espacio.xl },
});
