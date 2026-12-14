import { SplashScreen, Stack, ThemeProvider } from 'expo-router';
import { StatusBar } from 'expo-status-bar';
import { useEffect } from 'react';

import { AuthProvider, useAuth } from '@/auth/AuthContext';
import { temaNavegacion } from '@/theme';

// La pantalla de carga sigue visible hasta saber si hay sesión.
SplashScreen.preventAutoHideAsync();

export default function RootLayout() {
  return (
    <ThemeProvider value={temaNavegacion}>
      <AuthProvider>
        <Navegacion />
        <StatusBar style="light" />
      </AuthProvider>
    </ThemeProvider>
  );
}

function Navegacion() {
  const { usuario, cargando } = useAuth();

  useEffect(() => {
    if (!cargando) SplashScreen.hide();
  }, [cargando]);

  if (cargando) return null;

  return (
    <Stack screenOptions={{ headerShown: false }}>
      {/* Sin sesión solo existen login y registro; con sesión, solo la app. */}
      <Stack.Protected guard={!usuario}>
        <Stack.Screen name="(auth)" />
      </Stack.Protected>
      <Stack.Protected guard={!!usuario}>
        <Stack.Screen name="(app)" />
      </Stack.Protected>
    </Stack>
  );
}
