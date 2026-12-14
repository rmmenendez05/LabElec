import { useState } from 'react';

import { authApi } from '@/api/auth';
import { API_URL } from '@/api/client';
import { useAuth, useUsuario } from '@/auth/AuthContext';
import { Boton, Campo, Contenido, Dato, Estado, Seccion, Tarjeta, Texto } from '@/components/ui';
import { useAccion } from '@/hooks/useAccion';
import { confirmar, notificar } from '@/utils/dialogos';
import { textoEnum } from '@/theme';

export default function PerfilScreen() {
  const usuario = useUsuario();
  const { logout, refrescarUsuario } = useAuth();
  const [nombre, setNombre] = useState(usuario.nombre);
  const [apellidos, setApellidos] = useState(usuario.apellidos);
  const [actual, setActual] = useState('');
  const [nueva, setNueva] = useState('');
  const guardarPerfil = useAccion(authApi.editarPerfil);
  const cambiarPassword = useAccion(authApi.cambiarPassword);
  const salir = useAccion(logout);

  async function guardar() {
    const r = await guardarPerfil.ejecutar({ nombre: nombre.trim(), apellidos: apellidos.trim() });
    if (r.ok) {
      await refrescarUsuario();
      notificar('Datos guardados');
    }
  }

  async function cambiar() {
    if (nueva.length < 8) return notificar('La nueva contraseña debe tener al menos 8 caracteres');
    const r = await cambiarPassword.ejecutar(actual, nueva);
    if (r.ok) {
      setActual('');
      setNueva('');
      notificar('Contraseña cambiada');
    }
  }

  async function cerrarSesion() {
    if (await confirmar('¿Cerrar la sesión?', 'Cerrar sesión', 'Salir')) await salir.ejecutar();
  }

  return (
    <Contenido>
      <Tarjeta>
        <Dato etiqueta="Email" valor={usuario.email} />
        <Dato etiqueta="Rol" valor={<Estado valor={usuario.rol} texto={textoEnum(usuario.rol)} />} />
      </Tarjeta>

      <Seccion titulo="Datos personales">
        <Campo etiqueta="Nombre" value={nombre} onChangeText={setNombre} />
        <Campo etiqueta="Apellidos" value={apellidos} onChangeText={setApellidos} />
        <Boton titulo="Guardar" variante="secundario" onPress={guardar} cargando={guardarPerfil.enCurso}
          deshabilitado={!nombre.trim() || !apellidos.trim()} />
      </Seccion>

      <Seccion titulo="Cambiar contraseña">
        <Campo etiqueta="Contraseña actual" value={actual} onChangeText={setActual} secureTextEntry />
        <Campo etiqueta="Nueva contraseña" value={nueva} onChangeText={setNueva} secureTextEntry />
        <Boton titulo="Cambiar contraseña" variante="secundario" onPress={cambiar} cargando={cambiarPassword.enCurso}
          deshabilitado={!actual || !nueva} />
      </Seccion>

      <Boton titulo="Cerrar sesión" variante="peligro" icono="log-out-outline" onPress={cerrarSesion} cargando={salir.enCurso} />
      <Texto suave style={{ textAlign: 'center', fontSize: 11 }}>Servidor: {API_URL}</Texto>
    </Contenido>
  );
}
