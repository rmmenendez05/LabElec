import { router, useLocalSearchParams } from 'expo-router';
import { useState } from 'react';
import { View } from 'react-native';

import { usuariosApi } from '@/api/auth';
import { PRIORIDADES, puestosApi } from '@/api/puestos';
import type { ParteIncidente, Prioridad } from '@/api/types';
import { useAuth } from '@/auth/AuthContext';
import { Permiso } from '@/auth/permisos';
import { Boton, Campo, Chips, Contenido, Dato, Estado, EstadoCarga, s, Seccion, Tarjeta, Texto } from '@/components/ui';
import { useAccion } from '@/hooks/useAccion';
import { useCarga } from '@/hooks/useCarga';
import { textoEnum } from '@/theme';
import { textoFechaHora } from '@/utils/fechas';

/** R4 · Parte de incidente: seguimiento (prioridad, técnico, en reparación) y cierre. */
export default function ParteScreen() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const { puede } = useAuth();
  const parte = useCarga(() => puestosApi.parte(id), [id]);
  const gestiona = puede(Permiso.PARTES_GESTIONAR);

  return (
    <Contenido refrescando={parte.cargando && parte.datos !== undefined} alRefrescar={parte.recargar}>
      <EstadoCarga carga={parte}>
        {(p) => (
          <>
            <Tarjeta>
              <View style={s.filaEntre}>
                <Texto style={{ fontWeight: '700', fontSize: 18, flex: 1 }}>{p.titulo}</Texto>
                <Estado valor={p.estado} />
              </View>
              {p.descripcion ? <Texto>{p.descripcion}</Texto> : null}
              <Dato etiqueta="Prioridad" valor={<Estado valor={p.prioridad} />} />
              <Dato etiqueta="Abierto" valor={textoFechaHora(p.abierto_en)} />
              <Dato etiqueta="Incidencias agrupadas" valor={p.incidencias_ids.length} />
              <Dato etiqueta="Puesto inhabilitado" valor={p.puesto_inhabilitado ? 'Sí' : 'No'} />
              {p.cerrado_en ? <Dato etiqueta="Cerrado" valor={textoFechaHora(p.cerrado_en)} /> : null}
              {p.resolucion ? <Dato etiqueta="Resolución" valor={p.resolucion} /> : null}
            </Tarjeta>
            <Boton titulo="Ver puesto" variante="texto" compacto
              onPress={() => router.push({ pathname: '/puestos/[id]', params: { id: p.puesto_id } })} />
            {gestiona && p.estado !== 'CERRADO' ? <GestionParte parte={p} alCambiar={parte.recargar} /> : null}
          </>
        )}
      </EstadoCarga>
    </Contenido>
  );
}

function GestionParte({ parte, alCambiar }: { parte: ParteIncidente; alCambiar: () => void }) {
  const tecnicos = useCarga(() => usuariosApi.listar({ rol: 'ADMIN', activo: true }));
  const gestionar = useAccion(puestosApi.gestionarParte);
  const cerrar = useAccion(puestosApi.cerrarParte);
  const [resolucion, setResolucion] = useState('');

  async function cambiar(datos: Parameters<typeof puestosApi.gestionarParte>[1]) {
    if ((await gestionar.ejecutar(parte.id, datos)).ok) alCambiar();
  }

  return (
    <>
      <Seccion titulo="Seguimiento">
        <Chips<Prioridad> etiqueta="Prioridad" valor={parte.prioridad}
          opciones={PRIORIDADES.map((p) => ({ valor: p, etiqueta: textoEnum(p) }))}
          onCambiar={(v) => v && v !== parte.prioridad && cambiar({ prioridad: v })} />
        <EstadoCarga carga={tecnicos}>
          {(lista) => (
            <Chips etiqueta="Técnico asignado" valor={parte.tecnico_id} permitirNinguna
              opciones={lista.map((u) => ({ valor: u.id, etiqueta: `${u.nombre} ${u.apellidos}` }))}
              onCambiar={(v) => cambiar({ tecnico_id: v })} />
          )}
        </EstadoCarga>
        {parte.estado === 'ABIERTO' ? (
          <Boton titulo="Pasar a «en reparación»" variante="secundario" cargando={gestionar.enCurso}
            onPress={() => cambiar({ estado: 'EN_REPARACION' })} />
        ) : null}
      </Seccion>
      <Seccion titulo="Cerrar parte">
        <Campo etiqueta="Resolución" placeholder="Se cambió el fusible de la fuente" value={resolucion}
          onChangeText={setResolucion} multiline />
        <Texto suave>Al cerrar, sus incidencias pasan a resueltas y el puesto vuelve a estar libre si no hay otros partes.</Texto>
        <Boton titulo="Cerrar parte" cargando={cerrar.enCurso} deshabilitado={!resolucion.trim()}
          onPress={async () => {
            if ((await cerrar.ejecutar(parte.id, resolucion.trim())).ok) alCambiar();
          }} />
      </Seccion>
    </>
  );
}
