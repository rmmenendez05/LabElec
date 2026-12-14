import { router } from 'expo-router';
import { useState } from 'react';
import { View } from 'react-native';

import { puestosApi } from '@/api/puestos';
import { entero } from '@/components/FormMaterial';
import { Boton, Campo, Contenido, Fila, Texto } from '@/components/ui';
import { useAccion } from '@/hooks/useAccion';

/** R4 · Alta de un puesto en el mapa (administrador). */
export default function NuevoPuestoScreen() {
  const [codigo, setCodigo] = useState('');
  const [nombre, setNombre] = useState('');
  const [fila, setFila] = useState('');
  const [columna, setColumna] = useState('');
  const [equipos, setEquipos] = useState('');
  const crear = useAccion(puestosApi.crear);
  const nFila = entero(fila);
  const nColumna = entero(columna);
  const valido = !!codigo.trim() && nFila !== null && nFila >= 1 && nColumna !== null && nColumna >= 1;

  return (
    <Contenido>
      <Campo etiqueta="Código" placeholder="A1" value={codigo} onChangeText={setCodigo} autoCapitalize="characters" />
      <Campo etiqueta="Nombre (opcional)" value={nombre} onChangeText={setNombre} />
      <Fila>
        <View style={{ flex: 1 }}>
          <Campo etiqueta="Fila" placeholder="1" value={fila} onChangeText={setFila} keyboardType="number-pad" />
        </View>
        <View style={{ flex: 1 }}>
          <Campo etiqueta="Columna" placeholder="1" value={columna} onChangeText={setColumna} keyboardType="number-pad" />
        </View>
      </Fila>
      <Campo etiqueta="Equipos (separados por comas)" placeholder="Osciloscopio, Fuente, Generador" value={equipos}
        onChangeText={setEquipos} />
      <Texto suave>La fila y la columna colocan el puesto en el mapa; no puede haber dos en la misma posición.</Texto>
      <Boton titulo="Dar de alta" cargando={crear.enCurso} deshabilitado={!valido}
        onPress={async () => {
          if (!valido) return;
          const r = await crear.ejecutar({
            codigo: codigo.trim(),
            nombre: nombre.trim() || null,
            // En pantalla se cuenta desde 1; el backend, desde 0.
            fila: nFila! - 1,
            columna: nColumna! - 1,
            equipos: equipos.split(',').map((e) => e.trim()).filter(Boolean),
          });
          if (r.ok) router.back();
        }} />
    </Contenido>
  );
}
