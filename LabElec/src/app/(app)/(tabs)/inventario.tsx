import { router } from 'expo-router';
import { useEffect, useState } from 'react';
import { FlatList, View } from 'react-native';

import { inventarioApi } from '@/api/inventario';
import type { EstadoMaterial } from '@/api/types';
import { useAuth } from '@/auth/AuthContext';
import { Permiso } from '@/auth/permisos';
import { MaterialItem } from '@/components/items';
import { Aviso, Boton, Campo, Cargando, Chips, Fila, s, Vacio } from '@/components/ui';
import { useCarga } from '@/hooks/useCarga';
import { espacio } from '@/theme';

const ESTADOS: { valor: EstadoMaterial; etiqueta: string }[] = [
  { valor: 'DISPONIBLE', etiqueta: 'Disponible' },
  { valor: 'STOCK_BAJO', etiqueta: 'Stock bajo' },
  { valor: 'AGOTADO', etiqueta: 'Agotado' },
];

/** Espera ``ms`` sin cambios antes de devolver el valor (para no buscar en cada tecla). */
function useDiferido<T>(valor: T, ms = 300): T {
  const [v, setV] = useState(valor);
  useEffect(() => {
    const t = setTimeout(() => setV(valor), ms);
    return () => clearTimeout(t);
  }, [valor, ms]);
  return v;
}

/** R3 · Listado de material con búsqueda y filtros. */
export default function InventarioScreen() {
  const { puede } = useAuth();
  const [busqueda, setBusqueda] = useState('');
  const [categoria, setCategoria] = useState<string | null>(null);
  const [estado, setEstado] = useState<EstadoMaterial | null>(null);
  const q = useDiferido(busqueda);

  const materiales = useCarga(
    () => inventarioApi.materiales({ q, categoria: categoria ?? undefined, estado: estado ?? undefined }),
    [q, categoria, estado],
  );
  const categorias = useCarga(() => inventarioApi.categorias());

  const cabecera = (
    <View style={{ gap: espacio.s, marginBottom: espacio.s }}>
      <Fila style={{ flexWrap: 'wrap' }}>
        {puede(Permiso.INVENTARIO_GESTIONAR) ? (
          <Boton titulo="Nuevo" icono="add" compacto onPress={() => router.push('/inventario/nuevo')} />
        ) : null}
        <Boton titulo="Préstamos" icono="swap-horizontal" variante="secundario" compacto
          onPress={() => router.push('/inventario/prestamos')} />
        {puede(Permiso.STOCK_AVISOS_VER) ? (
          <Boton titulo="Avisos" icono="warning-outline" variante="secundario" compacto
            onPress={() => router.push('/inventario/avisos')} />
        ) : null}
        {puede(Permiso.MATERIAL_MARCAR_DEFECTUOSO) ? (
          <Boton titulo="Reportes" icono="construct-outline" variante="secundario" compacto
            onPress={() => router.push('/inventario/reportes')} />
        ) : null}
        {puede(Permiso.ASIGNATURA_MATERIAL_INDICAR) ? (
          <Boton titulo="Por asignatura" icono="school-outline" variante="secundario" compacto
            onPress={() => router.push('/inventario/asignaturas')} />
        ) : null}
      </Fila>
      <Campo etiqueta="Buscar" placeholder="Nombre, categoría, ubicación…" value={busqueda} onChangeText={setBusqueda}
        autoCorrect={false} clearButtonMode="while-editing" />
      <Chips etiqueta="Categoría" opciones={(categorias.datos ?? []).map((c) => ({ valor: c, etiqueta: c }))}
        valor={categoria} onCambiar={setCategoria} permitirNinguna />
      <Chips etiqueta="Estado" opciones={ESTADOS} valor={estado} onCambiar={setEstado} permitirNinguna />
      {materiales.error ? <Aviso mensaje={materiales.error} onReintentar={materiales.recargar} /> : null}
    </View>
  );

  return (
    <FlatList
      style={s.pantalla}
      contentContainerStyle={[s.contenido, { gap: espacio.s }]}
      data={materiales.datos ?? []}
      keyExtractor={(m) => m.id}
      renderItem={({ item }) => (
        <MaterialItem material={item} onPress={() => router.push({ pathname: '/inventario/[id]', params: { id: item.id } })} />
      )}
      ListHeaderComponent={cabecera}
      ListEmptyComponent={materiales.datos === undefined ? <Cargando /> : <Vacio mensaje="No hay material que coincida" />}
      refreshing={materiales.cargando && materiales.datos !== undefined}
      onRefresh={materiales.recargar}
      keyboardShouldPersistTaps="handled"
    />
  );
}
