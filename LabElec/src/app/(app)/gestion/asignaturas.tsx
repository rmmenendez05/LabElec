import { useState } from 'react';
import { View } from 'react-native';

import { turnosApi } from '@/api/turnos';
import type { Asignatura, Grupo } from '@/api/types';
import { Boton, Campo, Contenido, EstadoCarga, Fila, s, Seccion, Tarjeta, Texto } from '@/components/ui';
import { useAccion } from '@/hooks/useAccion';
import { useCarga } from '@/hooks/useCarga';
import { confirmar } from '@/utils/dialogos';

/** R1 · Asignaturas y grupos, necesarios para dar de alta turnos (administrador). */
export default function AsignaturasScreen() {
  const asignaturas = useCarga(() => turnosApi.asignaturas());
  const grupos = useCarga(() => turnosApi.grupos());

  function recargar() {
    void asignaturas.recargar();
    void grupos.recargar();
  }

  return (
    <Contenido refrescando={asignaturas.cargando && asignaturas.datos !== undefined} alRefrescar={recargar}>
      <NuevaAsignatura alCrear={recargar} />
      <Seccion titulo="Asignaturas">
        <EstadoCarga carga={asignaturas} vacio={(l) => (l.length ? null : 'Todavía no hay asignaturas')}>
          {(lista) =>
            lista.map((a) => (
              <AsignaturaItem key={a.id} asignatura={a} alCambiar={recargar}
                grupos={(grupos.datos ?? []).filter((g) => g.asignatura_id === a.id)} />
            ))
          }
        </EstadoCarga>
      </Seccion>
    </Contenido>
  );
}

function NuevaAsignatura({ alCrear }: { alCrear: () => void }) {
  const [codigo, setCodigo] = useState('');
  const [nombre, setNombre] = useState('');
  const [curso, setCurso] = useState('');
  const crear = useAccion(turnosApi.crearAsignatura);
  return (
    <Seccion titulo="Nueva asignatura">
      <Fila>
        <View style={{ width: 110 }}>
          <Campo etiqueta="Código" placeholder="ELEC1" value={codigo} onChangeText={setCodigo} autoCapitalize="characters" />
        </View>
        <View style={{ flex: 1 }}>
          <Campo etiqueta="Nombre" placeholder="Electrónica Básica" value={nombre} onChangeText={setNombre} />
        </View>
      </Fila>
      <Campo etiqueta="Curso (opcional)" placeholder="1º" value={curso} onChangeText={setCurso} />
      <Boton titulo="Añadir asignatura" icono="add" cargando={crear.enCurso} deshabilitado={!codigo.trim() || !nombre.trim()}
        onPress={async () => {
          const r = await crear.ejecutar({ codigo: codigo.trim(), nombre: nombre.trim(), curso: curso.trim() || null });
          if (r.ok) {
            setCodigo(''); setNombre(''); setCurso('');
            alCrear();
          }
        }} />
    </Seccion>
  );
}

function AsignaturaItem({ asignatura: a, grupos, alCambiar }: {
  asignatura: Asignatura;
  grupos: Grupo[];
  alCambiar: () => void;
}) {
  const [grupo, setGrupo] = useState('');
  const crearGrupo = useAccion(turnosApi.crearGrupo);
  const borrarGrupo = useAccion(turnosApi.borrarGrupo);
  const borrar = useAccion(turnosApi.borrarAsignatura);

  async function eliminar() {
    if (!(await confirmar('Solo se puede si no tiene grupos ni turnos.', `¿Eliminar ${a.codigo}?`, 'Eliminar'))) return;
    if ((await borrar.ejecutar(a.id)).ok) alCambiar();
  }

  return (
    <Tarjeta>
      <View style={s.filaEntre}>
        <Texto style={{ fontWeight: '700', flex: 1 }}>{a.codigo} · {a.nombre}</Texto>
        <Boton titulo="Eliminar" variante="texto" compacto onPress={eliminar} cargando={borrar.enCurso} />
      </View>
      {a.curso ? <Texto suave>Curso {a.curso}</Texto> : null}
      <Texto suave>Grupos: {grupos.length ? '' : 'ninguno'}</Texto>
      {grupos.map((g) => (
        <View key={g.id} style={s.filaEntre}>
          <Texto>{g.nombre}</Texto>
          <Boton titulo="Quitar" variante="texto" compacto
            onPress={async () => {
              if (!(await confirmar('Solo se puede si no tiene turnos.', `¿Eliminar el grupo ${g.nombre}?`, 'Eliminar'))) return;
              if ((await borrarGrupo.ejecutar(g.id)).ok) alCambiar();
            }} />
        </View>
      ))}
      <Fila>
        <View style={{ flex: 1 }}>
          <Campo etiqueta="Nuevo grupo" placeholder="L1" value={grupo} onChangeText={setGrupo} />
        </View>
        <View style={{ alignSelf: 'flex-end' }}>
          <Boton titulo="Añadir" compacto variante="secundario" cargando={crearGrupo.enCurso} deshabilitado={!grupo.trim()}
            onPress={async () => {
              if ((await crearGrupo.ejecutar({ nombre: grupo.trim(), asignatura_id: a.id })).ok) {
                setGrupo('');
                alCambiar();
              }
            }} />
        </View>
      </Fila>
    </Tarjeta>
  );
}
