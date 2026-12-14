import { useState } from 'react';
import { View } from 'react-native';

import type { Material, MaterialCrear } from '@/api/types';
import { Boton, Campo, Fila } from './ui';

/** Formulario de alta y de modificación de material (R3). */
export function FormMaterial({ inicial, titulo, enCurso, onGuardar }: {
  inicial?: Material;
  titulo: string;
  enCurso: boolean;
  onGuardar: (datos: MaterialCrear) => void;
}) {
  const [nombre, setNombre] = useState(inicial?.nombre ?? '');
  const [categoria, setCategoria] = useState(inicial?.categoria ?? '');
  const [ubicacion, setUbicacion] = useState(inicial?.ubicacion ?? '');
  const [cantidad, setCantidad] = useState(inicial ? String(inicial.cantidad) : '');
  const [minimo, setMinimo] = useState(inicial ? String(inicial.stock_minimo) : '0');
  const [descripcion, setDescripcion] = useState(inicial?.descripcion ?? '');

  const nCantidad = entero(cantidad);
  const nMinimo = entero(minimo);
  const valido = !!(nombre.trim() && categoria.trim() && ubicacion.trim() && nCantidad !== null && nMinimo !== null);

  return (
    <View style={{ gap: 12 }}>
      <Campo etiqueta="Nombre" value={nombre} onChangeText={setNombre} placeholder="Resistencia 1kΩ" />
      <Campo etiqueta="Categoría" value={categoria} onChangeText={setCategoria} placeholder="Componentes" />
      <Campo etiqueta="Ubicación" value={ubicacion} onChangeText={setUbicacion} placeholder="Armario A, cajón 3" />
      <Fila>
        <View style={{ flex: 1 }}>
          <Campo etiqueta="Cantidad total" value={cantidad} onChangeText={setCantidad} keyboardType="number-pad"
            error={cantidad && nCantidad === null ? 'Número entero ≥ 0' : null} />
        </View>
        <View style={{ flex: 1 }}>
          <Campo etiqueta="Stock mínimo" value={minimo} onChangeText={setMinimo} keyboardType="number-pad"
            error={minimo && nMinimo === null ? 'Número entero ≥ 0' : null} />
        </View>
      </Fila>
      <Campo etiqueta="Descripción (opcional)" value={descripcion} onChangeText={setDescripcion} multiline />
      <Boton titulo={titulo} cargando={enCurso} deshabilitado={!valido}
        onPress={() =>
          valido &&
          onGuardar({
            nombre: nombre.trim(),
            categoria: categoria.trim(),
            ubicacion: ubicacion.trim(),
            cantidad: nCantidad!,
            stock_minimo: nMinimo!,
            descripcion: descripcion.trim() || null,
          })
        } />
    </View>
  );
}

/** Entero ≥ 0 a partir de texto, o null si no lo es. */
export function entero(texto: string): number | null {
  return /^\d+$/.test(texto.trim()) ? Number.parseInt(texto, 10) : null;
}
