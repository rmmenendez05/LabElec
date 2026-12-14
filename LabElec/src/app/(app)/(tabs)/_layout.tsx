import { Ionicons } from '@expo/vector-icons';
import { Tabs } from 'expo-router/js-tabs';
import type { ComponentProps } from 'react';
import type { ColorValue } from 'react-native';

import { useAuth } from '@/auth/AuthContext';
import { Permiso } from '@/auth/permisos';
import { colores } from '@/theme';

type Icono = ComponentProps<typeof Ionicons>['name'];

function icono(nombre: Icono) {
  return function TabIcon({ color, size }: { color: ColorValue; size: number }) {
    return <Ionicons name={nombre} size={size} color={color as string} />;
  };
}

/** Pestañas comunes a todos los roles; «Gestión» solo existe para quien gestiona usuarios. */
export default function TabsLayout() {
  const { puede } = useAuth();

  return (
    <Tabs
      screenOptions={{
        headerStyle: { backgroundColor: colores.superficie },
        headerTintColor: colores.texto,
        tabBarStyle: { backgroundColor: colores.superficie, borderTopColor: colores.borde },
        tabBarActiveTintColor: colores.primario,
        tabBarInactiveTintColor: colores.textoSuave,
        sceneStyle: { backgroundColor: colores.fondo },
      }}>
      <Tabs.Screen name="index" options={{ title: 'Turnos', tabBarIcon: icono('calendar-outline') }} />
      <Tabs.Screen name="acceso-libre" options={{ title: 'Acceso libre', tabBarIcon: icono('time-outline') }} />
      <Tabs.Screen name="inventario" options={{ title: 'Inventario', tabBarIcon: icono('cube-outline') }} />
      <Tabs.Screen name="puestos" options={{ title: 'Puestos', tabBarIcon: icono('grid-outline') }} />
      <Tabs.Screen
        name="gestion"
        options={{
          title: 'Gestión',
          tabBarIcon: icono('settings-outline'),
          href: puede(Permiso.USUARIOS_GESTIONAR) ? undefined : null,
        }}
      />
      <Tabs.Screen name="perfil" options={{ title: 'Perfil', tabBarIcon: icono('person-circle-outline') }} />
    </Tabs>
  );
}
