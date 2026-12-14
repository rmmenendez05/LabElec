import { Link, router } from 'expo-router';
import { useState } from 'react';
import { KeyboardAvoidingView, Platform, StyleSheet, Text, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

import { API_URL, mensajeError } from '@/api/client';
import { useAuth } from '@/auth/AuthContext';
import { Aviso, Boton, Campo, Contenido, s as ui } from '@/components/ui';
import { colores, espacio } from '@/theme';

export default function LoginScreen() {
  const { login } = useAuth();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [errores, setErrores] = useState<{ email?: string; password?: string }>({});
  const [error, setError] = useState<string | null>(null);
  const [enviando, setEnviando] = useState(false);

  async function entrar() {
    const e: typeof errores = {};
    if (!/^\S+@\S+\.\S+$/.test(email.trim())) e.email = 'Introduce un email válido';
    if (!password) e.password = 'Introduce la contraseña';
    setErrores(e);
    if (Object.keys(e).length) return;

    setEnviando(true);
    setError(null);
    try {
      await login(email, password);
      router.replace('/');
    } catch (err) {
      setError(mensajeError(err));
    } finally {
      setEnviando(false);
    }
  }

  return (
    <SafeAreaView style={ui.pantalla}>
      <KeyboardAvoidingView behavior={Platform.OS === 'ios' ? 'padding' : undefined} style={{ flex: 1 }}>
        <Contenido>
          <View style={st.cabecera}>
            <Text style={st.logo}>LabElec</Text>
            <Text style={ui.textoSuave}>Laboratorio de Electrónica</Text>
          </View>
          {error ? <Aviso mensaje={error} /> : null}
          <Campo
            etiqueta="Email"
            value={email}
            onChangeText={setEmail}
            autoCapitalize="none"
            autoComplete="email"
            keyboardType="email-address"
            error={errores.email}
          />
          <Campo
            etiqueta="Contraseña"
            value={password}
            onChangeText={setPassword}
            secureTextEntry
            autoComplete="password"
            onSubmitEditing={entrar}
            error={errores.password}
          />
          <Boton titulo="Entrar" onPress={entrar} cargando={enviando} />
          <Link href="/registro" style={st.enlace}>
            ¿Eres alumno y no tienes cuenta? Regístrate
          </Link>
          <Text style={[ui.textoSuave, st.servidor]}>Servidor: {API_URL}</Text>
        </Contenido>
      </KeyboardAvoidingView>
    </SafeAreaView>
  );
}

const st = StyleSheet.create({
  cabecera: { alignItems: 'center', marginVertical: espacio.xl * 2, gap: espacio.xs },
  logo: { color: colores.primario, fontSize: 40, fontWeight: '800' },
  enlace: { color: colores.primario, textAlign: 'center', marginTop: espacio.m },
  servidor: { textAlign: 'center', marginTop: espacio.xl, fontSize: 11 },
});
