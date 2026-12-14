import { useMemo, useState } from 'react';
import { View } from 'react-native';

import { inventarioApi } from '@/api/inventario';
import { turnosApi } from '@/api/turnos';
import type { MaterialRequerido } from '@/api/types';
import { entero } from '@/components/FormMaterial';
import { Boton, Campo, Chips, Contenido, EstadoCarga, Fila, Seccion, Tarjeta, Texto } from '@/components/ui';
import { useAccion } from '@/hooks/useAccion';
import { useCarga } from '@/hooks/useCarga';
import { colores } from '@/theme';
import { notificar } from '@/utils/dialogos';

/** R3 · Material que necesita cada asignatura (lo indica el profesor que la imparte o el administrador). */
export default function MaterialAsignaturasScreen() {
  const asignaturas = useCarga(() => turnosApi.asignaturas());
  const materiales = useCarga(() => inventarioApi.materiales());
  const [asignaturaId, setAsignaturaId] = useState<string | null>(null);
  const necesidades = useCarga(
    () => (asignaturaId ? inventarioApi.necesidades(asignaturaId) : Promise.resolve(null)),
    [asignaturaId],
  );
  // null = sin cambios: se muestra lo guardado en el servidor.
  const [editada, setLista] = useState<Record<string, string> | null>(null);
  const [nuevo, setNuevo] = useState<string | null>(null);
  const guardar = useAccion(inventarioApi.fijarNecesidades);
  const porId = useMemo(() => new Map((materiales.datos ?? []).map((m) => [m.id, m])), [materiales.datos]);

  const guardada = necesidades.datos;
  const lista =
    editada ?? (guardada ? Object.fromEntries(guardada.materiales.map((m) => [m.material_id, String(m.cantidad)])) : {});

  const filas = Object.entries(lista);
  const validos = filas.every(([, c]) => (entero(c) ?? 0) >= 1);

  async function onGuardar() {
    if (!asignaturaId || !validos) return;
    const materialesReq: MaterialRequerido[] = filas.map(([material_id, c]) => ({ material_id, cantidad: entero(c)! }));
    if ((await guardar.ejecutar(asignaturaId, materialesReq)).ok) {
      notificar('Material de la asignatura guardado');
      setLista(null);
      void necesidades.recargar();
    }
  }

  return (
    <Contenido>
      <EstadoCarga carga={asignaturas} vacio={(l) => (l.length ? null : 'No hay asignaturas')}>
        {(as) => (
          <Chips etiqueta="Asignatura" valor={asignaturaId}
            onCambiar={(v) => {
              setAsignaturaId(v);
              setLista(null);
            }}
            opciones={as.map((a) => ({ valor: a.id, etiqueta: `${a.codigo} · ${a.nombre}` }))} />
        )}
      </EstadoCarga>
      {asignaturaId ? (
        <>
          <Seccion titulo="Material necesario por sesión">
            {filas.length === 0 ? <Texto suave>Sin material indicado.</Texto> : null}
            {filas.map(([mid, cantidad]) => {
              const m = porId.get(mid);
              const falta = m && (entero(cantidad) ?? 0) > m.disponible;
              return (
                <Tarjeta key={mid}>
                  <Fila>
                    <View style={{ flex: 1 }}>
                      <Texto style={{ fontWeight: '600' }}>{m?.nombre ?? mid}</Texto>
                      {m ? (
                        <Texto suave style={falta ? { color: colores.aviso } : undefined}>
                          {m.disponible} disponibles{falta ? ' · no llega' : ''}
                        </Texto>
                      ) : null}
                    </View>
                    <View style={{ width: 80 }}>
                      <Campo etiqueta="Cantidad" value={cantidad} keyboardType="number-pad"
                        onChangeText={(t) => setLista({ ...lista, [mid]: t })} />
                    </View>
                    <Boton titulo="Quitar" variante="texto" compacto
                      onPress={() => setLista(Object.fromEntries(filas.filter(([k]) => k !== mid)))} />
                  </Fila>
                </Tarjeta>
              );
            })}
          </Seccion>
          <Chips etiqueta="Añadir material" valor={nuevo}
            onCambiar={(v) => {
              setNuevo(null);
              if (v) setLista({ ...lista, [v]: '1' });
            }}
            opciones={(materiales.datos ?? []).filter((m) => !(m.id in lista)).map((m) => ({ valor: m.id, etiqueta: m.nombre }))} />
          <Boton titulo="Guardar" onPress={onGuardar} cargando={guardar.enCurso} deshabilitado={!validos} />
          <Texto suave>Si no impartes la asignatura, el servidor rechazará el cambio.</Texto>
        </>
      ) : null}
    </Contenido>
  );
}
