import { router } from 'expo-router';
import { useState } from 'react';
import { View } from 'react-native';

import { usuariosApi } from '@/api/auth';
import type { Rol, UsuarioPublico } from '@/api/types';
import { useUsuario } from '@/auth/AuthContext';
import { Boton, Chips, Contenido, Estado, EstadoCarga, Fila, s, Tarjeta, Texto } from '@/components/ui';
import { useAccion } from '@/hooks/useAccion';
import { useCarga } from '@/hooks/useCarga';
import { textoEnum } from '@/theme';
import { confirmar, notificar } from '@/utils/dialogos';

const ROLES: Rol[] = ['ADMIN', 'PROFESOR', 'ALUMNO'];

/** Gestión de cuentas (administrador). */
export default function UsuariosScreen() {
  const [rol, setRol] = useState<Rol | null>(null);
  const usuarios = useCarga(() => usuariosApi.listar({ rol: rol ?? undefined }), [rol]);

  return (
    <Contenido refrescando={usuarios.cargando && usuarios.datos !== undefined} alRefrescar={usuarios.recargar}>
      <Boton titulo="Nuevo usuario" icono="person-add-outline" onPress={() => router.push('/gestion/usuario-nuevo')} />
      <Chips etiqueta="Rol" opciones={ROLES.map((r) => ({ valor: r, etiqueta: textoEnum(r) }))} valor={rol}
        onCambiar={setRol} permitirNinguna />
      <EstadoCarga carga={usuarios} vacio={(l) => (l.length ? null : 'No hay usuarios')}>
        {(lista) => lista.map((u) => <UsuarioItem key={u.id} usuario={u} alCambiar={usuarios.recargar} />)}
      </EstadoCarga>
    </Contenido>
  );
}

function UsuarioItem({ usuario: u, alCambiar }: { usuario: UsuarioPublico; alCambiar: () => void }) {
  const yo = useUsuario();
  const estado = useAccion(usuariosApi.cambiarEstado);
  const reset = useAccion(usuariosApi.resetPassword);

  async function alternar() {
    const texto = u.activo ? 'No podrá iniciar sesión.' : 'Podrá volver a iniciar sesión.';
    if (!(await confirmar(texto, u.activo ? '¿Desactivar la cuenta?' : '¿Activar la cuenta?'))) return;
    if ((await estado.ejecutar(u.id, !u.activo)).ok) alCambiar();
  }

  async function resetear() {
    if (!(await confirmar('Se generará una contraseña temporal nueva.', '¿Restablecer contraseña?'))) return;
    const r = await reset.ejecutar(u.id);
    if (r.ok) notificar(`Contraseña temporal: ${r.valor.password_temporal}\nComunícasela al usuario.`, 'Contraseña restablecida');
  }

  return (
    <Tarjeta style={!u.activo ? s.inactivo : undefined}>
      <View style={s.filaEntre}>
        <Texto style={{ fontWeight: '700', flex: 1 }}>{u.nombre} {u.apellidos}</Texto>
        <Estado valor={u.rol} />
      </View>
      <Texto suave>{u.email}{u.activo ? '' : ' · desactivada'}</Texto>
      {u.id !== yo.id ? (
        <Fila>
          <Boton titulo={u.activo ? 'Desactivar' : 'Activar'} variante="texto" compacto onPress={alternar} cargando={estado.enCurso} />
          <Boton titulo="Restablecer contraseña" variante="texto" compacto onPress={resetear} cargando={reset.enCurso} />
        </Fila>
      ) : (
        <Texto suave>(tu cuenta)</Texto>
      )}
    </Tarjeta>
  );
}
