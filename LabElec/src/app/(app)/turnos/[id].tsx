import { router, useLocalSearchParams } from 'expo-router';
import { useState } from 'react';

import { inventarioApi } from '@/api/inventario';
import { puestosApi } from '@/api/puestos';
import { turnosApi } from '@/api/turnos';
import { useAuth, useUsuario } from '@/auth/AuthContext';
import { Permiso } from '@/auth/permisos';
import { Boton, ChipsMultiples, Contenido, Dato, EstadoCarga, Seccion, Tarjeta, Texto } from '@/components/ui';
import { useAccion } from '@/hooks/useAccion';
import { useCarga } from '@/hooks/useCarga';
import { colores } from '@/theme';
import { confirmar, notificar } from '@/utils/dialogos';
import { hhmm, NOMBRE_DIA } from '@/utils/fechas';

/** R1 · Detalle del turno, puestos asignados (R4) y material que necesita la asignatura (R3). */
export default function TurnoScreen() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const usuario = useUsuario();
  const { puede } = useAuth();
  const turno = useCarga(() => turnosApi.obtener(id), [id]);
  const puestos = useCarga(() => puestosApi.listar());
  const materiales = useCarga(() => inventarioApi.materiales());
  // null = sin cambios: se muestran los puestos que tiene el turno en el servidor.
  const [cambios, setCambios] = useState<string[] | null>(null);
  const guardarPuestos = useAccion(turnosApi.asignarPuestos);
  const borrar = useAccion(turnosApi.borrar);

  const t = turno.datos;
  const seleccion = cambios ?? t?.puestos_ids ?? [];
  const esAdmin = puede(Permiso.TURNOS_GESTIONAR_TODOS);
  const propio = t?.profesor_id === usuario.id;
  const puedeGestionar = esAdmin || (puede(Permiso.TURNOS_GESTIONAR_PROPIOS) && propio);
  const puedeAsignar = esAdmin || (puede(Permiso.PUESTOS_ASIGNAR) && propio);
  const nombreMaterial = new Map((materiales.datos ?? []).map((m) => [m.id, m]));
  const cambiado = cambios !== null && t !== undefined && [...cambios].sort().join() !== [...t.puestos_ids].sort().join();

  async function eliminar() {
    if (!(await confirmar('Se eliminará el turno del calendario.', '¿Eliminar turno?', 'Eliminar'))) return;
    if ((await borrar.ejecutar(id)).ok) router.back();
  }

  async function guardar() {
    const r = await guardarPuestos.ejecutar(id, seleccion);
    if (r.ok) {
      notificar('Puestos asignados');
      setCambios(null);
      void turno.recargar();
    }
  }

  return (
    <Contenido refrescando={turno.cargando && t !== undefined} alRefrescar={turno.recargar}>
      <EstadoCarga carga={turno}>
        {(d) => (
          <>
            <Tarjeta>
              <Dato etiqueta="Asignatura" valor={d.asignatura_nombre ?? d.asignatura_id} />
              <Dato etiqueta="Grupo" valor={d.grupo_nombre ?? d.grupo_id} />
              <Dato etiqueta="Profesor" valor={d.profesor_nombre ?? d.profesor_id} />
              <Dato etiqueta="Horario" valor={`${NOMBRE_DIA[d.dia]} ${hhmm(d.hora_inicio)} – ${hhmm(d.hora_fin)}`} />
            </Tarjeta>

            <Seccion titulo={`Puestos asignados (${d.puestos_ids.length})`}>
              {puedeAsignar ? (
                <EstadoCarga carga={puestos} vacio={(l) => (l.length ? null : 'No hay puestos dados de alta')}>
                  {(lista) => (
                    <>
                      <ChipsMultiples opciones={lista.map((p) => ({ valor: p.id, etiqueta: p.codigo }))}
                        valores={seleccion} onCambiar={setCambios} />
                      <Boton titulo="Guardar puestos" variante="secundario" compacto onPress={guardar}
                        cargando={guardarPuestos.enCurso} deshabilitado={!cambiado} />
                    </>
                  )}
                </EstadoCarga>
              ) : (
                <Texto suave>
                  {d.puestos_ids.length
                    ? d.puestos_ids.map((pid) => puestos.datos?.find((p) => p.id === pid)?.codigo ?? pid).join(', ')
                    : 'Sin puestos asignados'}
                </Texto>
              )}
            </Seccion>

            <MaterialAsignatura asignaturaId={d.asignatura_id} nombres={nombreMaterial} />

            {puedeGestionar ? (
              <Boton titulo="Eliminar turno" variante="peligro" icono="trash-outline" onPress={eliminar} cargando={borrar.enCurso} />
            ) : null}
          </>
        )}
      </EstadoCarga>
    </Contenido>
  );
}

function MaterialAsignatura({ asignaturaId, nombres }: {
  asignaturaId: string;
  nombres: Map<string, { nombre: string; disponible: number }>;
}) {
  const necesidades = useCarga(() => inventarioApi.necesidades(asignaturaId), [asignaturaId]);
  return (
    <Seccion titulo="Material necesario">
      <EstadoCarga carga={necesidades}
        vacio={(n) => (n.materiales.length ? null : 'La asignatura no tiene material indicado')}>
        {(n) =>
          n.materiales.map((m) => {
            const mat = nombres.get(m.material_id);
            const falta = mat !== undefined && mat.disponible < m.cantidad;
            return (
              <Dato key={m.material_id} etiqueta={mat?.nombre ?? m.material_id}
                valor={<Texto suave={!falta} style={falta ? { color: colores.aviso } : undefined}>
                  {m.cantidad} uds{mat ? ` · ${mat.disponible} disponibles` : ''}
                </Texto>} />
            );
          })
        }
      </EstadoCarga>
    </Seccion>
  );
}
