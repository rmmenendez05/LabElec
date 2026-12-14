import { router, useLocalSearchParams } from 'expo-router';
import { useState } from 'react';
import { Switch, View } from 'react-native';

import { PRIORIDADES, puestosApi } from '@/api/puestos';
import type { EstadoPuesto, Prioridad } from '@/api/types';
import { useAuth } from '@/auth/AuthContext';
import { Permiso } from '@/auth/permisos';
import {
  Boton, Campo, Chips, ChipsMultiples, Contenido, Dato, Estado, EstadoCarga, Fila, s, Seccion, Tarjeta, Texto,
} from '@/components/ui';
import { useAccion } from '@/hooks/useAccion';
import { useCarga } from '@/hooks/useCarga';
import { colores, textoEnum } from '@/theme';
import { confirmar, notificar } from '@/utils/dialogos';
import { textoFechaHora } from '@/utils/fechas';

const ESTADOS: EstadoPuesto[] = ['LIBRE', 'OCUPADO', 'RESERVADO', 'AVERIADO'];

/** R4 · Ficha del puesto: estado, notificar incidencia y abrir parte de incidente. */
export default function PuestoScreen() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const { puede } = useAuth();
  const puesto = useCarga(() => puestosApi.obtener(id), [id]);
  const incidencias = useCarga(() => puestosApi.incidencias({ puesto_id: id }), [id]);
  const partes = useCarga(
    () => (puede(Permiso.PARTES_ABRIR) ? puestosApi.partes({ puesto_id: id }) : Promise.resolve([])),
    [id],
  );
  const cambiarEstado = useAccion(puestosApi.cambiarEstado);
  const baja = useAccion(puestosApi.darDeBaja);

  function recargarTodo() {
    void puesto.recargar();
    void incidencias.recargar();
    void partes.recargar();
  }

  async function onEstado(estado: EstadoPuesto | null) {
    if (estado && (await cambiarEstado.ejecutar(id, estado)).ok) void puesto.recargar();
  }

  async function darDeBaja() {
    if (!(await confirmar('Dejará de aparecer en el mapa.', '¿Dar de baja el puesto?', 'Dar de baja'))) return;
    if ((await baja.ejecutar(id)).ok) router.back();
  }

  const pendientes = (incidencias.datos ?? []).filter((i) => i.estado === 'NOTIFICADA');

  return (
    <Contenido refrescando={puesto.cargando && puesto.datos !== undefined} alRefrescar={recargarTodo}>
      <EstadoCarga carga={puesto}>
        {(p) => (
          <>
            <Tarjeta>
              <View style={s.filaEntre}>
                <Texto style={{ fontWeight: '700', fontSize: 18 }}>Puesto {p.codigo}</Texto>
                <Estado valor={p.estado} />
              </View>
              {p.nombre ? <Texto suave>{p.nombre}</Texto> : null}
              <Dato etiqueta="Posición" valor={`Fila ${p.fila + 1}, columna ${p.columna + 1}`} />
              <Dato etiqueta="Equipos" valor={p.equipos.length ? p.equipos.join(', ') : '—'} />
              {p.observaciones ? <Dato etiqueta="Observaciones" valor={p.observaciones} /> : null}
            </Tarjeta>
            <Texto suave>
              El estado guardado es el de fondo; el mapa calcula además si está ocupado por un turno o reservado en cada
              momento.
            </Texto>
            {puede(Permiso.PUESTOS_GESTIONAR) ? (
              <>
                <Chips etiqueta="Cambiar estado" opciones={ESTADOS.map((e) => ({ valor: e, etiqueta: textoEnum(e) }))}
                  valor={p.estado} onCambiar={onEstado} />
                <Boton titulo="Dar de baja el puesto" variante="texto" compacto onPress={darDeBaja} />
              </>
            ) : null}
          </>
        )}
      </EstadoCarga>

      {puede(Permiso.INCIDENCIAS_NOTIFICAR) ? <NotificarIncidencia puestoId={id} alNotificar={recargarTodo} /> : null}

      <Seccion titulo="Incidencias del puesto">
        <EstadoCarga carga={incidencias} vacio={(l) => (l.length ? null : 'Sin incidencias')}>
          {(lista) =>
            lista.map((i) => (
              <Tarjeta key={i.id}>
                <View style={s.filaEntre}>
                  <Texto suave>{textoFechaHora(i.creada_en)}</Texto>
                  <Estado valor={i.estado} />
                </View>
                <Texto>{i.descripcion}</Texto>
              </Tarjeta>
            ))
          }
        </EstadoCarga>
      </Seccion>

      {puede(Permiso.PARTES_ABRIR) ? (
        <>
          <AbrirParte puestoId={id} pendientes={pendientes} alAbrir={recargarTodo} />
          <Seccion titulo="Partes de este puesto">
            <EstadoCarga carga={partes} vacio={(l) => (l.length ? null : 'Sin partes')}>
              {(lista) =>
                lista.map((pt) => (
                  <Tarjeta key={pt.id} onPress={() => router.push({ pathname: '/puestos/parte/[id]', params: { id: pt.id } })}
                    accessibilityLabel={pt.titulo}>
                    <View style={s.filaEntre}>
                      <Texto style={{ fontWeight: '600', flex: 1 }}>{pt.titulo}</Texto>
                      <Estado valor={pt.estado} />
                    </View>
                  </Tarjeta>
                ))
              }
            </EstadoCarga>
          </Seccion>
        </>
      ) : null}
    </Contenido>
  );
}

function NotificarIncidencia({ puestoId, alNotificar }: { puestoId: string; alNotificar: () => void }) {
  const [descripcion, setDescripcion] = useState('');
  const notificarInc = useAccion(puestosApi.notificar);
  return (
    <Seccion titulo="Notificar incidencia">
      <Campo etiqueta="¿Qué le pasa al puesto?" placeholder="El osciloscopio no enciende" value={descripcion}
        onChangeText={setDescripcion} multiline />
      <Boton titulo="Notificar" icono="megaphone-outline" cargando={notificarInc.enCurso} deshabilitado={!descripcion.trim()}
        onPress={async () => {
          if ((await notificarInc.ejecutar(puestoId, descripcion.trim())).ok) {
            setDescripcion('');
            notificar('Incidencia notificada');
            alNotificar();
          }
        }} />
    </Seccion>
  );
}

function AbrirParte({ puestoId, pendientes, alAbrir }: {
  puestoId: string;
  pendientes: { id: string; descripcion: string }[];
  alAbrir: () => void;
}) {
  const [abierto, setAbierto] = useState(false);
  const [titulo, setTitulo] = useState('');
  const [descripcion, setDescripcion] = useState('');
  const [prioridad, setPrioridad] = useState<Prioridad>('MEDIA');
  const [incidencias, setIncidencias] = useState<string[]>([]);
  const [inhabilitar, setInhabilitar] = useState(true);
  const abrir = useAccion(puestosApi.abrirParte);

  if (!abierto) {
    return <Boton titulo="Abrir parte de incidente" variante="secundario" icono="construct-outline" onPress={() => setAbierto(true)} />;
  }

  return (
    <Seccion titulo="Nuevo parte de incidente">
      <Campo etiqueta="Título" value={titulo} onChangeText={setTitulo} placeholder="Fuente de alimentación averiada" />
      <Campo etiqueta="Descripción" value={descripcion} onChangeText={setDescripcion} multiline />
      <Chips etiqueta="Prioridad" opciones={PRIORIDADES.map((p) => ({ valor: p, etiqueta: textoEnum(p) }))} valor={prioridad}
        onCambiar={(v) => v && setPrioridad(v)} />
      {pendientes.length ? (
        <ChipsMultiples etiqueta="Incidencias que agrupa" valores={incidencias} onCambiar={setIncidencias}
          opciones={pendientes.map((i) => ({ valor: i.id, etiqueta: i.descripcion.slice(0, 40) }))} />
      ) : null}
      <Fila>
        <Switch value={inhabilitar} onValueChange={setInhabilitar} trackColor={{ true: colores.primario }} />
        <Texto>Marcar el puesto como averiado hasta cerrar el parte</Texto>
      </Fila>
      <Fila>
        <Boton titulo="Abrir parte" cargando={abrir.enCurso} deshabilitado={!titulo.trim()}
          onPress={async () => {
            const r = await abrir.ejecutar({
              puesto_id: puestoId, titulo: titulo.trim(), descripcion: descripcion.trim(), prioridad,
              incidencias_ids: incidencias, inhabilitar_puesto: inhabilitar,
            });
            if (r.ok) {
              setAbierto(false);
              setTitulo(''); setDescripcion(''); setIncidencias([]);
              alAbrir();
            }
          }} />
        <Boton titulo="Cancelar" variante="texto" onPress={() => setAbierto(false)} />
      </Fila>
    </Seccion>
  );
}
