import { useState } from 'react';
import { KeyboardAvoidingView, Platform } from 'react-native';
import { router } from 'expo-router';

import { mensajeError } from '@/api/client';
import { useAuth } from '@/auth/AuthContext';
import { Aviso, Boton, Campo, Contenido, Texto } from '@/components/ui';

type Errores = Partial<Record<'email' | 'password' | 'repetir' | 'nombre' | 'apellidos' | 'grupo', string>>;

export default function RegistroScreen() {
  const { registrar } = useAuth();
  const [f, setF] = useState({ email: '', password: '', repetir: '', nombre: '', apellidos: '', grupo: '', curso: '' });
  const [errores, setErrores] = useState<Errores>({});
  const [error, setError] = useState<string | null>(null);
  const [enviando, setEnviando] = useState(false);
  const set = (k: keyof typeof f) => (v: string) => setF((x) => ({ ...x, [k]: v }));

  async function enviar() {
    const e: Errores = {};
    if (!/^\S+@\S+\.\S+$/.test(f.email.trim())) e.email = 'Email no válido';
    if (f.password.length < 8) e.password = 'Mínimo 8 caracteres';
    if (f.password !== f.repetir) e.repetir = 'Las contraseñas no coinciden';
    if (!f.nombre.trim()) e.nombre = 'Obligatorio';
    if (!f.apellidos.trim()) e.apellidos = 'Obligatorio';
    if (!f.grupo.trim()) e.grupo = 'Obligatorio';
    setErrores(e);
    if (Object.keys(e).length) return;

    setEnviando(true);
    setError(null);
    try {
      await registrar({
        email: f.email.trim(),
        password: f.password,
        nombre: f.nombre.trim(),
        apellidos: f.apellidos.trim(),
        grupo_id: f.grupo.trim(),
        curso: f.curso.trim() || null,
      });
      router.replace('/');
    } catch (err) {
      setError(mensajeError(err));
    } finally {
      setEnviando(false);
    }
  }

  return (
    <KeyboardAvoidingView behavior={Platform.OS === 'ios' ? 'padding' : undefined} style={{ flex: 1 }}>
      <Contenido>
        <Texto suave>Solo los alumnos se registran desde la app. Las cuentas de profesor las crea un administrador.</Texto>
        {error ? <Aviso mensaje={error} /> : null}
        <Campo etiqueta="Nombre" value={f.nombre} onChangeText={set('nombre')} error={errores.nombre} />
        <Campo etiqueta="Apellidos" value={f.apellidos} onChangeText={set('apellidos')} error={errores.apellidos} />
        <Campo etiqueta="Email" value={f.email} onChangeText={set('email')} autoCapitalize="none"
          keyboardType="email-address" error={errores.email} />
        <Campo etiqueta="Grupo" value={f.grupo} onChangeText={set('grupo')} placeholder="Código del grupo, p. ej. ELEC1-A"
          autoCapitalize="characters" error={errores.grupo} />
        <Campo etiqueta="Curso (opcional)" value={f.curso} onChangeText={set('curso')} placeholder="2º" />
        <Campo etiqueta="Contraseña" value={f.password} onChangeText={set('password')} secureTextEntry error={errores.password} />
        <Campo etiqueta="Repite la contraseña" value={f.repetir} onChangeText={set('repetir')} secureTextEntry
          error={errores.repetir} />
        <Boton titulo="Crear cuenta" onPress={enviar} cargando={enviando} />
      </Contenido>
    </KeyboardAvoidingView>
  );
}
