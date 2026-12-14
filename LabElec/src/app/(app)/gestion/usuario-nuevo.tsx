import { router } from 'expo-router';
import { useState } from 'react';

import { usuariosApi } from '@/api/auth';
import { turnosApi } from '@/api/turnos';
import type { Rol, TipoAdministrador } from '@/api/types';
import { Boton, Campo, Chips, ChipsMultiples, Contenido, EstadoCarga, Texto } from '@/components/ui';
import { useAccion } from '@/hooks/useAccion';
import { useCarga } from '@/hooks/useCarga';
import { textoEnum } from '@/theme';
import { notificar } from '@/utils/dialogos';

/** Alta de cuentas por el administrador (los alumnos también pueden registrarse solos). */
export default function NuevoUsuarioScreen() {
  const [rol, setRol] = useState<Rol>('PROFESOR');
  const [nombre, setNombre] = useState('');
  const [apellidos, setApellidos] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  // Datos propios de cada rol
  const [tipo, setTipo] = useState<TipoAdministrador>('TECNICO');
  const [departamento, setDepartamento] = useState('');
  const [asignaturasIds, setAsignaturasIds] = useState<string[]>([]);
  const [grupoId, setGrupoId] = useState<string | null>(null);
  const [curso, setCurso] = useState('');

  const asignaturas = useCarga(() => turnosApi.asignaturas());
  const grupos = useCarga(() => turnosApi.grupos());
  const crear = useAccion(usuariosApi.crear);

  const valido =
    !!(nombre.trim() && apellidos.trim() && /\S+@\S+\.\S+/.test(email.trim()) && password.length >= 8) &&
    (rol !== 'ALUMNO' || !!grupoId);

  function datosRol(): Record<string, unknown> {
    if (rol === 'ADMIN') return { tipo };
    if (rol === 'PROFESOR') return { departamento: departamento.trim() || null, asignaturas_ids: asignaturasIds };
    return { grupo_id: grupoId, curso: curso.trim() || null };
  }

  async function guardar() {
    if (!valido) return;
    const r = await crear.ejecutar({
      email: email.trim(), password_temporal: password, nombre: nombre.trim(), apellidos: apellidos.trim(), rol,
      datos_rol: datosRol(),
    });
    if (r.ok) {
      notificar(`Cuenta creada para ${r.valor.email}`);
      router.back();
    }
  }

  return (
    <Contenido>
      <Chips<Rol> etiqueta="Rol" valor={rol} onCambiar={(v) => v && setRol(v)}
        opciones={(['PROFESOR', 'ADMIN', 'ALUMNO'] as Rol[]).map((r) => ({ valor: r, etiqueta: textoEnum(r) }))} />
      <Campo etiqueta="Nombre" value={nombre} onChangeText={setNombre} />
      <Campo etiqueta="Apellidos" value={apellidos} onChangeText={setApellidos} />
      <Campo etiqueta="Email" value={email} onChangeText={setEmail} keyboardType="email-address" autoCapitalize="none"
        autoCorrect={false} />
      <Campo etiqueta="Contraseña temporal (mín. 8)" value={password} onChangeText={setPassword} autoCapitalize="none"
        error={password && password.length < 8 ? 'Mínimo 8 caracteres' : null} />

      {rol === 'ADMIN' ? (
        <Chips<TipoAdministrador> etiqueta="Tipo" valor={tipo} onCambiar={(v) => v && setTipo(v)}
          opciones={[{ valor: 'TECNICO', etiqueta: 'Técnico' }, { valor: 'RESPONSABLE', etiqueta: 'Responsable' }]} />
      ) : null}
      {rol === 'PROFESOR' ? (
        <>
          <Campo etiqueta="Departamento (opcional)" value={departamento} onChangeText={setDepartamento} />
          <EstadoCarga carga={asignaturas}>
            {(lista) =>
              lista.length ? (
                <ChipsMultiples etiqueta="Asignaturas que imparte" valores={asignaturasIds} onCambiar={setAsignaturasIds}
                  opciones={lista.map((a) => ({ valor: a.id, etiqueta: a.codigo }))} />
              ) : (
                <Texto suave>Aún no hay asignaturas: créalas antes en «Asignaturas y grupos».</Texto>
              )
            }
          </EstadoCarga>
        </>
      ) : null}
      {rol === 'ALUMNO' ? (
        <>
          <EstadoCarga carga={grupos} vacio={(l) => (l.length ? null : 'No hay grupos: créalos en Asignaturas y grupos')}>
            {(lista) => (
              <Chips etiqueta="Grupo" valor={grupoId} onCambiar={setGrupoId}
                opciones={lista.map((g) => ({ valor: g.id, etiqueta: g.nombre }))} />
            )}
          </EstadoCarga>
          <Campo etiqueta="Curso (opcional)" value={curso} onChangeText={setCurso} placeholder="2025-2026" />
        </>
      ) : null}

      <Boton titulo="Crear cuenta" onPress={guardar} cargando={crear.enCurso} deshabilitado={!valido} />
    </Contenido>
  );
}
