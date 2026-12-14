import {
  diaDeFecha, hhmm, horaActual, isoFecha, normalizarFecha, normalizarHora, parseFecha, proximosDiasLaborables, textoFecha,
} from '@/utils/fechas';

describe('utilidades de fechas', () => {
  it('isoFecha usa la fecha local, sin pasar por UTC', () => {
    expect(isoFecha(new Date(2026, 11, 14, 23, 59))).toBe('2026-12-14');
    expect(isoFecha(new Date(2026, 0, 5))).toBe('2026-01-05');
  });

  it('parseFecha es la inversa de isoFecha', () => {
    expect(isoFecha(parseFecha('2026-03-09'))).toBe('2026-03-09');
  });

  it('diaDeFecha devuelve el día del backend o null en fin de semana', () => {
    expect(diaDeFecha(new Date(2026, 11, 14))).toBe('LUNES');
    expect(diaDeFecha(new Date(2026, 11, 18))).toBe('VIERNES');
    expect(diaDeFecha(new Date(2026, 11, 19))).toBeNull(); // sábado
    expect(diaDeFecha(new Date(2026, 11, 20))).toBeNull(); // domingo
  });

  it('proximosDiasLaborables salta el fin de semana', () => {
    const dias = proximosDiasLaborables(3, new Date(2026, 11, 18)); // viernes
    expect(dias.map((d) => d.fecha)).toEqual(['2026-12-18', '2026-12-21', '2026-12-22']);
    expect(dias.map((d) => d.dia)).toEqual(['VIERNES', 'LUNES', 'MARTES']);
    expect(dias[0].etiqueta).toBe('Vie 18 dic');
  });

  it('normalizarHora acepta varios formatos y rechaza horas imposibles', () => {
    expect(normalizarHora('9:05')).toBe('09:05');
    expect(normalizarHora('0905')).toBe('09:05');
    expect(normalizarHora(' 18:30 ')).toBe('18:30');
    expect(normalizarHora('24:00')).toBeNull();
    expect(normalizarHora('12:60')).toBeNull();
    expect(normalizarHora('mañana')).toBeNull();
  });

  it('normalizarFecha valida que la fecha exista', () => {
    expect(normalizarFecha('2026-1-5')).toBe('2026-01-05');
    expect(normalizarFecha('2026-02-30')).toBeNull();
    expect(normalizarFecha('05/01/2026')).toBeNull();
  });

  it('formatea fechas y horas para mostrar', () => {
    expect(hhmm('09:00:00')).toBe('09:00');
    expect(textoFecha('2026-12-15')).toBe('15 dic 2026');
    expect(horaActual(new Date(2026, 0, 1, 7, 3))).toBe('07:03');
  });
});
