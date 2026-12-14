import { useState } from 'react';
import { View } from 'react-native';

import { accesoLibreApi } from '@/api/accesoLibre';
import type { DiaSemana, FranjaLibre } from '@/api/types';
import { Boton, Campo, Chips, Contenido, EstadoCarga, Fila, s, Seccion, Tarjeta, Texto } from '@/components/ui';
import { useAccion } from '@/hooks/useAccion';
import { useCarga } from '@/hooks/useCarga';
import { confirmar } from '@/utils/dialogos';
import { DIAS, hhmm, NOMBRE_DIA, normalizarHora } from '@/utils/fechas';

/** R2 · Configuración de las franjas sin clase y su aforo (administrador). */
export default function FranjasScreen() {
  const franjas = useCarga(() => accesoLibreApi.franjas({ incluir_inactivas: true }));

  return (
    <Contenido refrescando={franjas.cargando && franjas.datos !== undefined} alRefrescar={franjas.recargar}>
      <NuevaFranja alCrear={franjas.recargar} />
      <Seccion titulo="Franjas configuradas">
        <EstadoCarga carga={franjas} vacio={(l) => (l.length ? null : 'Todavía no hay franjas')}>
          {(lista) =>
            [...lista]
              .sort((a, b) => DIAS.indexOf(a.dia) - DIAS.indexOf(b.dia) || a.hora_inicio.localeCompare(b.hora_inicio))
              .map((f) => <FranjaItem key={f.id} franja={f} alCambiar={franjas.recargar} />)
          }
        </EstadoCarga>
      </Seccion>
    </Contenido>
  );
}

function NuevaFranja({ alCrear }: { alCrear: () => void }) {
  const [dia, setDia] = useState<DiaSemana | null>(null);
  const [inicio, setInicio] = useState('');
  const [fin, setFin] = useState('');
  const [aforo, setAforo] = useState('');
  const [descripcion, setDescripcion] = useState('');
  const crear = useAccion(accesoLibreApi.crearFranja);
  const hi = normalizarHora(inicio);
  const hf = normalizarHora(fin);
  const nAforo = Number.parseInt(aforo, 10);
  const valido = !!(dia && hi && hf && hi < hf && nAforo > 0);

  async function guardar() {
    if (!valido) return;
    const r = await crear.ejecutar({
      dia: dia!, hora_inicio: hi!, hora_fin: hf!, aforo_maximo: nAforo, descripcion: descripcion.trim() || null,
    });
    if (r.ok) {
      setInicio(''); setFin(''); setAforo(''); setDescripcion('');
      alCrear();
    }
  }

  return (
    <Seccion titulo="Nueva franja">
      <Chips opciones={DIAS.map((d) => ({ valor: d, etiqueta: NOMBRE_DIA[d] }))} valor={dia} onCambiar={setDia} />
      <Fila>
        <View style={{ flex: 1 }}>
          <Campo etiqueta="Inicio" placeholder="15:00" value={inicio} onChangeText={setInicio} maxLength={5}
            keyboardType="numbers-and-punctuation" />
        </View>
        <View style={{ flex: 1 }}>
          <Campo etiqueta="Fin" placeholder="18:00" value={fin} onChangeText={setFin} maxLength={5}
            keyboardType="numbers-and-punctuation" />
        </View>
        <View style={{ flex: 1 }}>
          <Campo etiqueta="Aforo" placeholder="20" value={aforo} onChangeText={setAforo} keyboardType="number-pad" />
        </View>
      </Fila>
      <Campo etiqueta="Descripción (opcional)" value={descripcion} onChangeText={setDescripcion} />
      {hi && hf && hi >= hf ? <Texto suave>El fin debe ser posterior al inicio.</Texto> : null}
      <Boton titulo="Añadir franja" icono="add" onPress={guardar} cargando={crear.enCurso} deshabilitado={!valido} />
    </Seccion>
  );
}

function FranjaItem({ franja, alCambiar }: { franja: FranjaLibre; alCambiar: () => void }) {
  const [aforo, setAforo] = useState(String(franja.aforo_maximo));
  const editar = useAccion(accesoLibreApi.editarFranja);
  const borrar = useAccion(accesoLibreApi.borrarFranja);
  const nAforo = Number.parseInt(aforo, 10);

  async function guardarAforo() {
    if ((await editar.ejecutar(franja.id, { aforo_maximo: nAforo })).ok) alCambiar();
  }
  async function alternar() {
    if ((await editar.ejecutar(franja.id, { activa: !franja.activa })).ok) alCambiar();
  }
  async function eliminar() {
    if (!(await confirmar('Solo se puede si no tiene reservas futuras activas; si no, desactívala.', '¿Eliminar franja?', 'Eliminar'))) return;
    if ((await borrar.ejecutar(franja.id)).ok) alCambiar();
  }

  return (
    <Tarjeta style={!franja.activa ? s.inactivo : undefined}>
      <Texto style={{ fontWeight: '700' }}>
        {NOMBRE_DIA[franja.dia]} {hhmm(franja.hora_inicio)} – {hhmm(franja.hora_fin)}
        {franja.activa ? '' : ' (inactiva)'}
      </Texto>
      {franja.descripcion ? <Texto suave>{franja.descripcion}</Texto> : null}
      <Fila>
        <View style={{ width: 90 }}>
          <Campo etiqueta="Aforo" value={aforo} onChangeText={setAforo} keyboardType="number-pad" />
        </View>
        <View style={{ flex: 1, alignSelf: 'flex-end' }}>
          <Boton titulo="Guardar aforo" variante="secundario" compacto onPress={guardarAforo} cargando={editar.enCurso}
            deshabilitado={!(nAforo > 0) || nAforo === franja.aforo_maximo} />
        </View>
      </Fila>
      <Fila>
        <Boton titulo={franja.activa ? 'Desactivar' : 'Activar'} variante="texto" compacto onPress={alternar} />
        <Boton titulo="Eliminar" variante="texto" compacto onPress={eliminar} cargando={borrar.enCurso} />
      </Fila>
    </Tarjeta>
  );
}
