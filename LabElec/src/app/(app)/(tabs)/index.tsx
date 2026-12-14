import { router } from 'expo-router';
import { useState } from 'react';
import { Text } from 'react-native';

import { turnosApi } from '@/api/turnos';
import { useAuth, useUsuario } from '@/auth/AuthContext';
import { Permiso } from '@/auth/permisos';
import { TurnoItem } from '@/components/items';
import { Boton, Chips, Contenido, EstadoCarga, Seccion, s } from '@/components/ui';
import { useCarga } from '@/hooks/useCarga';
import { diaDeFecha, DIAS, NOMBRE_DIA } from '@/utils/fechas';

type Vista = 'todos' | 'mios';

/** R1 · Calendario semanal de turnos. */
export default function TurnosScreen() {
  const usuario = useUsuario();
  const { puede } = useAuth();
  const esProfesor = usuario.rol === 'PROFESOR';
  const [vista, setVista] = useState<Vista>(esProfesor ? 'mios' : 'todos');
  const carga = useCarga(
    () => turnosApi.semana(vista === 'mios' ? { profesor_id: usuario.id } : {}),
    [vista, usuario.id],
  );
  const hoy = diaDeFecha(new Date());
  const gestiona = puede(Permiso.TURNOS_GESTIONAR_TODOS) || puede(Permiso.TURNOS_GESTIONAR_PROPIOS);

  return (
    <Contenido refrescando={carga.cargando && carga.datos !== undefined} alRefrescar={carga.recargar}>
      {esProfesor ? (
        <Chips<Vista>
          opciones={[{ valor: 'mios', etiqueta: 'Mis turnos' }, { valor: 'todos', etiqueta: 'Todo el laboratorio' }]}
          valor={vista}
          onCambiar={(v) => v && setVista(v)}
        />
      ) : null}
      {gestiona ? <Boton titulo="Nuevo turno" icono="add" onPress={() => router.push('/turnos/nuevo')} /> : null}
      <EstadoCarga carga={carga}>
        {(semana) =>
          DIAS.map((dia) => (
            <Seccion key={dia} titulo={`${NOMBRE_DIA[dia]}${dia === hoy ? ' · hoy' : ''}`}>
              {semana[dia].length === 0 ? (
                <Text style={s.textoSuave}>Sin clases: laboratorio disponible</Text>
              ) : (
                semana[dia].map((t) => (
                  <TurnoItem
                    key={t.id}
                    turno={t}
                    destacado={t.profesor_id === usuario.id}
                    onPress={() => router.push({ pathname: '/turnos/[id]', params: { id: t.id } })}
                  />
                ))
              )}
            </Seccion>
          ))
        }
      </EstadoCarga>
    </Contenido>
  );
}
