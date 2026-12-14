import type { DiaSemana } from '@/api/types';

export const DIAS: DiaSemana[] = ['LUNES', 'MARTES', 'MIERCOLES', 'JUEVES', 'VIERNES'];

export const NOMBRE_DIA: Record<DiaSemana, string> = {
  LUNES: 'Lunes',
  MARTES: 'Martes',
  MIERCOLES: 'Miércoles',
  JUEVES: 'Jueves',
  VIERNES: 'Viernes',
};

const MESES = ['ene', 'feb', 'mar', 'abr', 'may', 'jun', 'jul', 'ago', 'sep', 'oct', 'nov', 'dic'];

/** Fecha local en formato ISO "AAAA-MM-DD" (sin pasar por UTC). */
export function isoFecha(d: Date): string {
  const mm = String(d.getMonth() + 1).padStart(2, '0');
  const dd = String(d.getDate()).padStart(2, '0');
  return `${d.getFullYear()}-${mm}-${dd}`;
}

/** "AAAA-MM-DD" → Date local a las 00:00. */
export function parseFecha(iso: string): Date {
  const [a, m, d] = iso.split('-').map(Number);
  return new Date(a, m - 1, d);
}

/** Día de la semana del backend, o null en fin de semana. */
export function diaDeFecha(d: Date): DiaSemana | null {
  const i = d.getDay(); // 0 = domingo
  return i >= 1 && i <= 5 ? DIAS[i - 1] : null;
}

export interface DiaLaborable {
  fecha: string;
  dia: DiaSemana;
  etiqueta: string;
}

/** Los próximos ``n`` días laborables, empezando por ``desde`` si lo es. */
export function proximosDiasLaborables(n: number, desde: Date = new Date()): DiaLaborable[] {
  const res: DiaLaborable[] = [];
  const d = new Date(desde.getFullYear(), desde.getMonth(), desde.getDate());
  while (res.length < n) {
    const dia = diaDeFecha(d);
    if (dia) res.push({ fecha: isoFecha(d), dia, etiqueta: `${NOMBRE_DIA[dia].slice(0, 3)} ${d.getDate()} ${MESES[d.getMonth()]}` });
    d.setDate(d.getDate() + 1);
  }
  return res;
}

/** "09:00:00" → "09:00". */
export function hhmm(hora: string): string {
  return hora.slice(0, 5);
}

/** Acepta "9:5", "09:05" o "0905" y devuelve "09:05"; null si no es una hora válida. */
export function normalizarHora(texto: string): string | null {
  const limpio = texto.trim();
  const m = /^(\d{1,2}):?(\d{2})$/.exec(limpio) ?? /^(\d{1,2}):(\d{1})$/.exec(limpio);
  if (!m) return null;
  const h = Number(m[1]);
  const min = Number(m[2]);
  if (h > 23 || min > 59) return null;
  return `${String(h).padStart(2, '0')}:${String(min).padStart(2, '0')}`;
}

/** Acepta "AAAA-MM-DD" (o "AAAA-M-D") y lo devuelve normalizado; null si la fecha no existe. */
export function normalizarFecha(texto: string): string | null {
  const m = /^(\d{4})-(\d{1,2})-(\d{1,2})$/.exec(texto.trim());
  if (!m) return null;
  const d = new Date(Number(m[1]), Number(m[2]) - 1, Number(m[3]));
  if (d.getFullYear() !== Number(m[1]) || d.getMonth() !== Number(m[2]) - 1 || d.getDate() !== Number(m[3])) return null;
  return isoFecha(d);
}

/** "2026-12-15" → "15 dic 2026". */
export function textoFecha(iso: string): string {
  const d = parseFecha(iso.slice(0, 10));
  return `${d.getDate()} ${MESES[d.getMonth()]} ${d.getFullYear()}`;
}

/** Fecha y hora ISO del backend → "15 dic 2026, 10:30". */
export function textoFechaHora(iso: string | null | undefined): string {
  if (!iso) return '—';
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  return `${d.getDate()} ${MESES[d.getMonth()]} ${d.getFullYear()}, ${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`;
}

/** Hora local actual "HH:MM". */
export function horaActual(d: Date = new Date()): string {
  return `${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`;
}
