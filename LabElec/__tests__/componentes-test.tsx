import { fireEvent, render, screen } from '@testing-library/react-native';
import { Text } from 'react-native';

import type { PuestoEnMapa } from '@/api/types';
import { LeyendaPuestos, MapaPuestos } from '@/components/MapaPuestos';
import { Boton, Chips, ChipsMultiples, Estado, EstadoCarga } from '@/components/ui';

const puesto = (codigo: string, fila: number, columna: number, estado: PuestoEnMapa['estado_actual']): PuestoEnMapa => ({
  puesto: {
    id: `id-${codigo}`, codigo, nombre: null, fila, columna, equipos: [], estado: 'LIBRE', activo: true, observaciones: null,
  },
  estado_actual: estado,
  turno_id: null,
  reserva_id: null,
});

describe('MapaPuestos (R4)', () => {
  const mapa = [puesto('A1', 0, 0, 'LIBRE'), puesto('A2', 0, 1, 'OCUPADO'), puesto('B2', 1, 1, 'AVERIADO')];

  it('pinta cada puesto con su estado actual y deja huecos vacíos', async () => {
    await render(<MapaPuestos puestos={mapa} />);
    expect(screen.getByLabelText('Puesto A1: Libre')).toBeOnTheScreen();
    expect(screen.getByLabelText('Puesto A2: Ocupado')).toBeOnTheScreen();
    expect(screen.getByLabelText('Puesto B2: Averiado')).toBeOnTheScreen();
    expect(screen.queryByTestId('puesto-B1')).toBeNull();
  });

  it('avisa del puesto pulsado', async () => {
    const onPulsar = jest.fn();
    await render(<MapaPuestos puestos={mapa} onPulsar={onPulsar} />);
    await fireEvent.press(screen.getByTestId('puesto-A2'));
    expect(onPulsar).toHaveBeenCalledWith(mapa[1]);
  });

  it('la leyenda cuenta los puestos de cada estado', async () => {
    await render(<LeyendaPuestos puestos={mapa} />);
    expect(screen.getByText('Libre (1)')).toBeOnTheScreen();
    expect(screen.getByText('Reservado (0)')).toBeOnTheScreen();
  });
});

describe('componentes básicos', () => {
  it('Estado muestra el texto legible del enum', async () => {
    await render(<Estado valor="STOCK_BAJO" />);
    expect(screen.getByTestId('estado-STOCK_BAJO')).toHaveTextContent('Stock bajo');
  });

  it('Chips selecciona y, con permitirNinguna, deselecciona', async () => {
    const onCambiar = jest.fn();
    const opciones = [{ valor: 'a', etiqueta: 'Opción A' }, { valor: 'b', etiqueta: 'Opción B' }];
    const { rerender } = await render(<Chips opciones={opciones} valor={null} onCambiar={onCambiar} permitirNinguna />);
    await fireEvent.press(screen.getByText('Opción B'));
    expect(onCambiar).toHaveBeenLastCalledWith('b');

    await rerender(<Chips opciones={opciones} valor="b" onCambiar={onCambiar} permitirNinguna />);
    expect(screen.getByRole('button', { name: 'Opción B' })).toBeSelected();
    await fireEvent.press(screen.getByText('Opción B'));
    expect(onCambiar).toHaveBeenLastCalledWith(null);
  });

  it('ChipsMultiples añade y quita valores', async () => {
    const onCambiar = jest.fn();
    const opciones = [{ valor: 'p1', etiqueta: 'P1' }, { valor: 'p2', etiqueta: 'P2' }];
    await render(<ChipsMultiples opciones={opciones} valores={['p1']} onCambiar={onCambiar} />);
    await fireEvent.press(screen.getByText('P2'));
    expect(onCambiar).toHaveBeenLastCalledWith(['p1', 'p2']);
    await fireEvent.press(screen.getByText('P1'));
    expect(onCambiar).toHaveBeenLastCalledWith([]);
  });

  it('Boton deshabilitado no responde', async () => {
    const onPress = jest.fn();
    await render(<Boton titulo="Guardar" onPress={onPress} deshabilitado />);
    await fireEvent.press(screen.getByText('Guardar'));
    expect(onPress).not.toHaveBeenCalled();
  });

  describe('EstadoCarga', () => {
    const base = { cargando: false, error: null, recargar: jest.fn() };

    it('muestra el error con opción de reintentar si no hay datos', async () => {
      const recargar = jest.fn();
      await render(
        <EstadoCarga carga={{ ...base, datos: undefined, error: 'Sin conexión', recargar }}>
          {() => <Text>contenido</Text>}
        </EstadoCarga>,
      );
      expect(screen.getByRole('alert')).toHaveTextContent(/Sin conexión/);
      await fireEvent.press(screen.getByText('Reintentar'));
      expect(recargar).toHaveBeenCalled();
    });

    it('muestra el mensaje de vacío o el contenido', async () => {
      const { rerender } = await render(
        <EstadoCarga carga={{ ...base, datos: [] as string[] }} vacio={(d) => (d.length ? null : 'Nada por aquí')}>
          {(d) => <Text>{d.join(',')}</Text>}
        </EstadoCarga>,
      );
      expect(screen.getByText('Nada por aquí')).toBeOnTheScreen();
      await rerender(
        <EstadoCarga carga={{ ...base, datos: ['x', 'y'] }} vacio={(d) => (d.length ? null : 'Nada por aquí')}>
          {(d) => <Text>{d.join(',')}</Text>}
        </EstadoCarga>,
      );
      expect(screen.getByText('x,y')).toBeOnTheScreen();
    });
  });
});
