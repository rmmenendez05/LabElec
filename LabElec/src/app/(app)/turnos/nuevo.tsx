import { router } from 'expo-router';
import { useState } from 'react';
import { View } from 'react-native';

import { usuariosApi } from '@/api/auth';
import { turnosApi } from '@/api/turnos';
import type { DiaSemana } from '@/api/types';
import { useAuth, useUsuario } from '@/auth/AuthContext';
import { Permiso } from '@/auth/permisos';
import { Boton, Campo, Chips, Contenido, EstadoCarga, Fila, Texto } from '@/components/ui';
import { useAccion } from '@/hooks/useAccion';
import { useCarga } from '@/hooks/useCarga';
import { DIAS, NOMBRE_DIA, normalizarHora } from '@/utils/fechas';

/** R1 · Alta de un turno fijo. El backend rechaza solapes (409) y asignaturas que no impartes (403). */
export default function NuevoTurnoScreen() {
  const usuario = useUsuario();
  const { puede } = useAuth();
  const esAdmin = puede(Permiso.TURNOS_GESTIONAR_TODOS);

  const asignaturas = useCarga(() => turnosApi.asignaturas());
  const [asignaturaId, setAsignaturaId] = useState<string | null>(null);
  const grupos = useCarga(
    () => (asignaturaId ? turnosApi.grupos(asignaturaId) : Promise.resolve([])),
    [asignaturaId],
  );
  const profesores = useCarga(() => (esAdmin ? usuariosApi.listar({ rol: 'PROFESOR', activo: true }) : Promise.resolve([])));

  const [grupoId, setGrupoId] = useState<string | null>(null);
  const [profesorId, setProfesorId] = useState<string | null>(esAdmin ? null : usuario.id);
  const [dia, setDia] = useState<DiaSemana | null>(null);
  const [inicio, setInicio] = useState('');
  const [fin, setFin] = useState('');
  const crear = useAccion(turnosApi.crear);

  const horaInicio = normalizarHora(inicio);
  const horaFin = normalizarHora(fin);
  const ordenOk = !horaInicio || !horaFin || horaInicio < horaFin;
  const valido = !!(asignaturaId && grupoId && profesorId && dia && horaInicio && horaFin && ordenOk);

  async function guardar() {
    if (!valido) return;
    const r = await crear.ejecutar({
      asignatura_id: asignaturaId!,
      grupo_id: grupoId!,
      profesor_id: profesorId!,
      dia: dia!,
      hora_inicio: horaInicio!,
      hora_fin: horaFin!,
    });
    if (r.ok) router.back();
  }

  return (
    <Contenido>
      <EstadoCarga carga={asignaturas}
        vacio={(l) => (l.length ? null : 'No hay asignaturas. El administrador debe darlas de alta en Gestión.')}>
        {(lista) => (
          <Chips etiqueta="Asignatura" opciones={lista.map((a) => ({ valor: a.id, etiqueta: `${a.codigo} · ${a.nombre}` }))}
            valor={asignaturaId} onCambiar={(v) => { setAsignaturaId(v); setGrupoId(null); }} />
        )}
      </EstadoCarga>
      {asignaturaId ? (
        <EstadoCarga carga={grupos} vacio={(l) => (l.length ? null : 'Esta asignatura no tiene grupos')}>
          {(lista) => (
            <Chips etiqueta="Grupo" opciones={lista.map((g) => ({ valor: g.id, etiqueta: g.nombre }))}
              valor={grupoId} onCambiar={setGrupoId} />
          )}
        </EstadoCarga>
      ) : null}
      {esAdmin ? (
        <EstadoCarga carga={profesores} vacio={(l) => (l.length ? null : 'No hay profesores activos')}>
          {(lista) => (
            <Chips etiqueta="Profesor" opciones={lista.map((p) => ({ valor: p.id, etiqueta: `${p.nombre} ${p.apellidos}` }))}
              valor={profesorId} onCambiar={setProfesorId} />
          )}
        </EstadoCarga>
      ) : null}
      <Chips etiqueta="Día" opciones={DIAS.map((d) => ({ valor: d, etiqueta: NOMBRE_DIA[d] }))} valor={dia} onCambiar={setDia} />
      <Fila>
        <View style={{ flex: 1 }}>
          <Campo etiqueta="Inicio (HH:MM)" placeholder="09:00" value={inicio} onChangeText={setInicio} maxLength={5}
            keyboardType="numbers-and-punctuation" error={inicio && !horaInicio ? 'Formato HH:MM' : null} />
        </View>
        <View style={{ flex: 1 }}>
          <Campo etiqueta="Fin (HH:MM)" placeholder="11:00" value={fin} onChangeText={setFin} maxLength={5}
            keyboardType="numbers-and-punctuation"
            error={fin && !horaFin ? 'Formato HH:MM' : !ordenOk ? 'Debe ser posterior al inicio' : null} />
        </View>
      </Fila>
      <Texto suave>No puede solaparse con otro turno ni con una franja de acceso libre.</Texto>
      <Boton titulo="Crear turno" onPress={guardar} cargando={crear.enCurso} deshabilitado={!valido} />
    </Contenido>
  );
}

