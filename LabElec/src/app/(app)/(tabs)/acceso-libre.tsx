import { router } from 'expo-router';
import { useMemo, useState } from 'react';
import { Text, View } from 'react-native';

import { accesoLibreApi } from '@/api/accesoLibre';
import { puestosApi } from '@/api/puestos';
import type { Disponibilidad } from '@/api/types';
import { useAuth } from '@/auth/AuthContext';
import { Permiso } from '@/auth/permisos';
import { Boton, Chips, Contenido, EstadoCarga, Fila, s, Seccion, Tarjeta, Texto } from '@/components/ui';
import { useAccion } from '@/hooks/useAccion';
import { useCarga } from '@/hooks/useCarga';
import { colores } from '@/theme';
import { hhmm, NOMBRE_DIA, proximosDiasLaborables, textoFecha } from '@/utils/fechas';
import { notificar } from '@/utils/dialogos';

/** R2 · Franjas sin clase de un día, plazas libres y reserva (alumnos). */
export default function AccesoLibreScreen() {
  const { puede } = useAuth();
  const dias = useMemo(() => proximosDiasLaborables(10), []);
  const [fecha, setFecha] = useState(dias[0].fecha);
  const carga = useCarga(() => accesoLibreApi.disponibilidad(fecha), [fecha]);
  const puestos = useCarga(() => puestosApi.listar());
  const codigos = useMemo(() => new Map((puestos.datos ?? []).map((p) => [p.id, p.codigo])), [puestos.datos]);
  const reservaAlumno = puede(Permiso.RESERVAS_CREAR_PROPIAS);
  const gestionaTodas = puede(Permiso.RESERVAS_GESTIONAR_TODAS);

  return (
    <Contenido refrescando={carga.cargando && carga.datos !== undefined} alRefrescar={carga.recargar}>
      <Fila style={{ flexWrap: 'wrap' }}>
        {reservaAlumno ? (
          <Boton titulo="Mis reservas" variante="secundario" compacto icono="bookmark-outline"
            onPress={() => router.push('/acceso-libre/reservas')} />
        ) : null}
        {gestionaTodas ? (
          <Boton titulo="Reservas" variante="secundario" compacto icono="list-outline"
            onPress={() => router.push('/acceso-libre/reservas')} />
        ) : null}
        {puede(Permiso.ACCESO_LIBRE_CONFIGURAR) ? (
          <Boton titulo="Franjas y aforo" variante="secundario" compacto icono="options-outline"
            onPress={() => router.push('/acceso-libre/franjas')} />
        ) : null}
      </Fila>
      <Chips etiqueta="Día" opciones={dias.map((d) => ({ valor: d.fecha, etiqueta: d.etiqueta }))} valor={fecha}
        onCambiar={(v) => v && setFecha(v)} />
      <Seccion titulo={`Laboratorio libre · ${textoFecha(fecha)}`}>
        <EstadoCarga carga={carga} vacio={(d) => (d.length ? null : 'No hay franjas de acceso libre ese día')}>
          {(lista) =>
            lista.map((d) => (
              <FranjaDisponible key={d.franja.id} disp={d} puedeReservar={reservaAlumno} codigos={codigos}
                alReservar={carga.recargar} />
            ))
          }
        </EstadoCarga>
      </Seccion>
    </Contenido>
  );
}

function FranjaDisponible({ disp, puedeReservar, codigos, alReservar }: {
  disp: Disponibilidad;
  puedeReservar: boolean;
  codigos: Map<string, string>;
  alReservar: () => void;
}) {
  const [puesto, setPuesto] = useState<string | null>(null);
  const reservar = useAccion(accesoLibreApi.reservar);
  const lleno = disp.plazas_libres === 0;
  const ocupacion = disp.aforo_maximo ? disp.plazas_ocupadas / disp.aforo_maximo : 1;

  async function enviar() {
    const r = await reservar.ejecutar({ franja_id: disp.franja.id, fecha: disp.fecha, puesto_id: puesto });
    if (r.ok) {
      notificar(puesto ? `Puesto ${codigos.get(puesto)} reservado` : 'Plaza reservada');
      setPuesto(null);
      alReservar();
    }
  }

  return (
    <Tarjeta>
      <View style={s.filaEntre}>
        <Text style={[s.texto, { fontWeight: '700' }]}>
          {NOMBRE_DIA[disp.franja.dia]} {hhmm(disp.franja.hora_inicio)} – {hhmm(disp.franja.hora_fin)}
        </Text>
        <Text style={{ color: lleno ? colores.peligro : colores.exito, fontWeight: '700' }}>
          {disp.plazas_libres} / {disp.aforo_maximo} libres
        </Text>
      </View>
      {disp.franja.descripcion ? <Texto suave>{disp.franja.descripcion}</Texto> : null}
      <View style={{ height: 6, borderRadius: 3, backgroundColor: colores.superficie2, overflow: 'hidden' }}>
        <View style={{ width: `${Math.min(ocupacion, 1) * 100}%`, height: 6,
          backgroundColor: lleno ? colores.peligro : ocupacion > 0.75 ? colores.aviso : colores.exito }} />
      </View>
      {puedeReservar && !lleno ? (
        <>
          {disp.puestos_libres.length > 0 ? (
            <Chips
              etiqueta="Puesto (opcional)"
              opciones={disp.puestos_libres.map((id) => ({ valor: id, etiqueta: codigos.get(id) ?? id.slice(0, 4) }))}
              valor={puesto}
              onCambiar={setPuesto}
              permitirNinguna
            />
          ) : null}
          <Boton titulo={puesto ? `Reservar puesto ${codigos.get(puesto) ?? ''}` : 'Reservar plaza'} compacto
            onPress={enviar} cargando={reservar.enCurso} />
        </>
      ) : null}
      {lleno ? <Texto suave>Aforo completo</Texto> : null}
    </Tarjeta>
  );
}
