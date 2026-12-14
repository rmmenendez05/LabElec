import { Ionicons } from '@expo/vector-icons';
import { router, type Href } from 'expo-router';
import type { ComponentProps } from 'react';
import { Text, View } from 'react-native';

import { Contenido, s, Tarjeta, Texto } from '@/components/ui';
import { colores } from '@/theme';

const OPCIONES: { titulo: string; detalle: string; icono: ComponentProps<typeof Ionicons>['name']; ruta: Href }[] = [
  { titulo: 'Usuarios', detalle: 'Crear profesores y administradores, activar o desactivar cuentas', icono: 'people-outline', ruta: '/gestion/usuarios' },
  { titulo: 'Asignaturas y grupos', detalle: 'Altas y bajas para poder crear turnos', icono: 'school-outline', ruta: '/gestion/asignaturas' },
  { titulo: 'Franjas de acceso libre', detalle: 'Horario sin clase y aforo máximo', icono: 'time-outline', ruta: '/acceso-libre/franjas' },
  { titulo: 'Préstamos', detalle: 'Registrar préstamos y devoluciones', icono: 'swap-horizontal', ruta: '/inventario/prestamos' },
  { titulo: 'Partes de incidente', detalle: 'Reparaciones de puestos', icono: 'construct-outline', ruta: '/puestos/partes' },
];

/** Accesos del administrador (la pestaña solo se muestra a quien gestiona usuarios). */
export default function GestionScreen() {
  return (
    <Contenido>
      {OPCIONES.map((o) => (
        <Tarjeta key={o.titulo} onPress={() => router.push(o.ruta)} accessibilityLabel={o.titulo}>
          <View style={s.fila}>
            <Ionicons name={o.icono} size={24} color={colores.primario} />
            <View style={{ flex: 1 }}>
              <Text style={[s.texto, { fontWeight: '600' }]}>{o.titulo}</Text>
              <Texto suave>{o.detalle}</Texto>
            </View>
            <Ionicons name="chevron-forward" size={20} color={colores.textoSuave} />
          </View>
        </Tarjeta>
      ))}
    </Contenido>
  );
}
