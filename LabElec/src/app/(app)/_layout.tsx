import { Stack } from 'expo-router';

import { colores } from '@/theme';

/** Pantallas con sesión: las pestañas y, encima, las pantallas de detalle y formularios. */
export default function AppLayout() {
  return (
    <Stack
      screenOptions={{
        headerStyle: { backgroundColor: colores.superficie },
        headerTintColor: colores.texto,
        contentStyle: { backgroundColor: colores.fondo },
        headerBackButtonDisplayMode: 'minimal',
      }}>
      <Stack.Screen name="(tabs)" options={{ headerShown: false }} />
      <Stack.Screen name="turnos/nuevo" options={{ title: 'Nuevo turno', presentation: 'modal' }} />
      <Stack.Screen name="turnos/[id]" options={{ title: 'Turno' }} />
      <Stack.Screen name="acceso-libre/reservas" options={{ title: 'Reservas' }} />
      <Stack.Screen name="acceso-libre/franjas" options={{ title: 'Franjas de acceso libre' }} />
      <Stack.Screen name="inventario/[id]" options={{ title: 'Material' }} />
      <Stack.Screen name="inventario/nuevo" options={{ title: 'Nuevo material', presentation: 'modal' }} />
      <Stack.Screen name="inventario/prestamos" options={{ title: 'Préstamos' }} />
      <Stack.Screen name="inventario/avisos" options={{ title: 'Avisos de stock' }} />
      <Stack.Screen name="inventario/reportes" options={{ title: 'Reportes de defectos' }} />
      <Stack.Screen name="inventario/asignaturas" options={{ title: 'Material por asignatura' }} />
      <Stack.Screen name="puestos/[id]" options={{ title: 'Puesto' }} />
      <Stack.Screen name="puestos/nuevo" options={{ title: 'Nuevo puesto', presentation: 'modal' }} />
      <Stack.Screen name="puestos/incidencias" options={{ title: 'Incidencias' }} />
      <Stack.Screen name="puestos/partes" options={{ title: 'Partes de incidente' }} />
      <Stack.Screen name="puestos/parte/[id]" options={{ title: 'Parte' }} />
      <Stack.Screen name="gestion/usuarios" options={{ title: 'Usuarios' }} />
      <Stack.Screen name="gestion/usuario-nuevo" options={{ title: 'Nuevo usuario', presentation: 'modal' }} />
      <Stack.Screen name="gestion/asignaturas" options={{ title: 'Asignaturas y grupos' }} />
    </Stack>
  );
}
