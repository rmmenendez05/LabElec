import { DarkTheme, type Theme } from 'expo-router';

export const colores = {
  fondo: '#131313',
  superficie: '#1E1E1E',
  superficie2: '#2A2A2A',
  borde: '#3A3A3A',
  texto: '#F2F2F2',
  textoSuave: '#A3A3A3',
  primario: '#4F8EF7',
  peligro: '#E5484D',
  exito: '#30A46C',
  aviso: '#F5A524',
  morado: '#8E7CF0',
} as const;

export const espacio = { xs: 4, s: 8, m: 12, l: 16, xl: 24 } as const;
export const radio = { s: 6, m: 10, l: 16 } as const;
export const texto = { pequeño: 12, normal: 15, grande: 18, titulo: 24 } as const;

/** Color de cada estado que devuelve el backend (puestos, material, reservas, partes…). */
const COLOR_ESTADO: Record<string, string> = {
  LIBRE: colores.exito,
  DISPONIBLE: colores.exito,
  ACTIVA: colores.exito,
  ACTIVO: colores.exito,
  RESUELTA: colores.exito,
  CONFIRMADO: colores.exito,
  OCUPADO: colores.aviso,
  STOCK_BAJO: colores.aviso,
  EN_PARTE: colores.aviso,
  EN_REPARACION: colores.aviso,
  PENDIENTE: colores.aviso,
  MEDIA: colores.aviso,
  RESERVADO: colores.primario,
  ABIERTO: colores.primario,
  NOTIFICADA: colores.primario,
  BAJA: colores.primario,
  INSUFICIENTE_PARA_ASIGNATURA: colores.morado,
  AVERIADO: colores.peligro,
  AGOTADO: colores.peligro,
  CANCELADA: colores.peligro,
  DESCARTADA: colores.peligro,
  DESCARTADO: colores.peligro,
  ALTA: colores.peligro,
  CERRADO: colores.textoSuave,
  DEVUELTO: colores.textoSuave,
};

export function colorEstado(estado: string): string {
  return COLOR_ESTADO[estado] ?? colores.textoSuave;
}

/** Texto legible de un valor de enum: "EN_REPARACION" → "En reparación". */
const TEXTOS: Record<string, string> = {
  EN_REPARACION: 'En reparación',
  STOCK_BAJO: 'Stock bajo',
  EN_PARTE: 'En parte',
  INSUFICIENTE_PARA_ASIGNATURA: 'Insuficiente para asignatura',
  MIERCOLES: 'Miércoles',
  TECNICO: 'Técnico',
};

export function textoEnum(valor: string): string {
  if (TEXTOS[valor]) return TEXTOS[valor];
  const t = valor.replace(/_/g, ' ').toLowerCase();
  return t.charAt(0).toUpperCase() + t.slice(1);
}

/** Tema de React Navigation (cabeceras y pestañas) con la paleta de la app. */
export const temaNavegacion: Theme = {
  ...DarkTheme,
  colors: {
    ...DarkTheme.colors,
    primary: colores.primario,
    background: colores.fondo,
    card: colores.superficie,
    text: colores.texto,
    border: colores.borde,
    notification: colores.peligro,
  },
};
