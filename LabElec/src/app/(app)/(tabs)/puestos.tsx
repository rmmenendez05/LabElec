import { router } from 'expo-router';
import { useMemo, useState } from 'react';

import { puestosApi } from '@/api/puestos';
import { useAuth } from '@/auth/AuthContext';
import { Permiso } from '@/auth/permisos';
import { LeyendaPuestos, MapaPuestos } from '@/components/MapaPuestos';
import { Boton, Campo, Chips, Contenido, EstadoCarga, Fila, Seccion, Texto } from '@/components/ui';
import { useCarga } from '@/hooks/useCarga';
import { horaActual, normalizarHora, proximosDiasLaborables, textoFecha } from '@/utils/fechas';

/** R4 · Mapa de puestos con su estado en el momento elegido (por defecto, ahora). */
export default function PuestosScreen() {
  const { puede } = useAuth();
  const dias = useMemo(() => proximosDiasLaborables(5), []);
  const [fecha, setFecha] = useState<string | null>(null);
  const [horaTexto, setHoraTexto] = useState('');
  const hora = normalizarHora(horaTexto);
  const carga = useCarga(() => puestosApi.mapa(fecha ?? undefined, hora ?? undefined), [fecha, hora]);
  const momento = fecha || hora ? `${fecha ? textoFecha(fecha) : 'hoy'} a las ${hora ?? horaActual()}` : 'ahora';

  return (
    <Contenido refrescando={carga.cargando && carga.datos !== undefined} alRefrescar={carga.recargar}>
      <Fila style={{ flexWrap: 'wrap' }}>
        <Boton titulo="Incidencias" icono="alert-circle-outline" variante="secundario" compacto
          onPress={() => router.push('/puestos/incidencias')} />
        {puede(Permiso.PUESTOS_GESTIONAR) ? (
          <Boton titulo="Alta de puesto" icono="add" compacto onPress={() => router.push('/puestos/nuevo')} />
        ) : null}
        {puede(Permiso.PARTES_ABRIR) ? (
          <Boton titulo="Partes" icono="construct-outline" variante="secundario" compacto
            onPress={() => router.push('/puestos/partes')} />
        ) : null}
      </Fila>
      <Chips etiqueta="Ver otro día (opcional)" opciones={dias.map((d) => ({ valor: d.fecha, etiqueta: d.etiqueta }))}
        valor={fecha} onCambiar={setFecha} permitirNinguna />
      <Campo etiqueta="Hora (opcional, HH:MM)" placeholder={horaActual()} value={horaTexto} onChangeText={setHoraTexto}
        keyboardType="numbers-and-punctuation" maxLength={5}
        error={horaTexto && !hora ? 'Formato HH:MM' : null} />
      <Seccion titulo={`Estado ${momento}`}>
        <LeyendaPuestos puestos={carga.datos} />
        <EstadoCarga carga={carga} vacio={(d) => (d.length ? null : 'Todavía no hay puestos dados de alta')}>
          {(mapa) => (
            <MapaPuestos puestos={mapa}
              onPulsar={(p) => router.push({ pathname: '/puestos/[id]', params: { id: p.puesto.id } })} />
          )}
        </EstadoCarga>
        <Texto suave>Toca un puesto para ver su detalle o notificar una incidencia.</Texto>
      </Seccion>
    </Contenido>
  );
}
