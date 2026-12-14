import { useMemo, useState } from 'react';
import { View } from 'react-native';

import { usuariosApi } from '@/api/auth';
import { inventarioApi } from '@/api/inventario';
import type { EstadoPrestamo, Prestamo } from '@/api/types';
import { useAuth } from '@/auth/AuthContext';
import { Permiso } from '@/auth/permisos';
import { entero } from '@/components/FormMaterial';
import { Boton, Campo, Chips, Contenido, Dato, Estado, EstadoCarga, Fila, s, Tarjeta, Texto } from '@/components/ui';
import { useAccion } from '@/hooks/useAccion';
import { useCarga } from '@/hooks/useCarga';
import { isoFecha, textoFecha, textoFechaHora } from '@/utils/fechas';

/** R3 · Préstamos y devoluciones. Para prestar, entra en la ficha del material. */
export default function PrestamosScreen() {
  const { puede } = useAuth();
  const gestor = puede(Permiso.PRESTAMOS_REGISTRAR);
  const [estado, setEstado] = useState<EstadoPrestamo | null>('ACTIVO');
  const prestamos = useCarga(() => inventarioApi.prestamos({ estado: estado ?? undefined }), [estado]);
  const materiales = useCarga(() => inventarioApi.materiales({ incluir_bajas: true }));
  const usuarios = useCarga(() => (gestor ? usuariosApi.listar() : Promise.resolve([])), [gestor]);
  const material = useMemo(() => new Map((materiales.datos ?? []).map((m) => [m.id, m.nombre])), [materiales.datos]);
  const usuario = useMemo(
    () => new Map((usuarios.datos ?? []).map((u) => [u.id, `${u.nombre} ${u.apellidos}`])),
    [usuarios.datos],
  );

  return (
    <Contenido refrescando={prestamos.cargando && prestamos.datos !== undefined} alRefrescar={prestamos.recargar}>
      <Texto suave>
        {gestor ? 'Para registrar un préstamo, abre el material en el inventario y pulsa «Prestar».' : 'Tus préstamos de material.'}
      </Texto>
      <Chips<EstadoPrestamo>
        opciones={[{ valor: 'ACTIVO', etiqueta: 'Activos' }, { valor: 'DEVUELTO', etiqueta: 'Devueltos' }]}
        valor={estado} onCambiar={setEstado} permitirNinguna />
      <EstadoCarga carga={prestamos} vacio={(l) => (l.length ? null : 'No hay préstamos')}>
        {(lista) =>
          lista.map((p) => (
            <PrestamoItem key={p.id} prestamo={p} gestor={gestor} alDevolver={prestamos.recargar}
              material={material.get(p.material_id) ?? p.material_id}
              usuario={gestor ? usuario.get(p.usuario_id) ?? p.usuario_id : null} />
          ))
        }
      </EstadoCarga>
    </Contenido>
  );
}

function PrestamoItem({ prestamo: p, material, usuario, gestor, alDevolver }: {
  prestamo: Prestamo;
  material: string;
  usuario: string | null;
  gestor: boolean;
  alDevolver: () => void;
}) {
  const [abierto, setAbierto] = useState(false);
  const [defectuosos, setDefectuosos] = useState('0');
  const devolver = useAccion(inventarioApi.devolver);
  const nDef = entero(defectuosos);
  const vencido = p.estado === 'ACTIVO' && !!p.fecha_devolucion_prevista && p.fecha_devolucion_prevista < isoFecha(new Date());

  return (
    <Tarjeta>
      <View style={s.filaEntre}>
        <Texto style={{ fontWeight: '700', flex: 1 }}>{p.cantidad} × {material}</Texto>
        <Estado valor={vencido ? 'VENCIDO' : p.estado} texto={vencido ? 'Vencido' : undefined} />
      </View>
      {usuario ? <Dato etiqueta="Usuario" valor={usuario} /> : null}
      <Dato etiqueta="Prestado" valor={textoFechaHora(p.fecha_prestamo)} />
      {p.fecha_devolucion_prevista ? <Dato etiqueta="Devolver antes de" valor={textoFecha(p.fecha_devolucion_prevista)} /> : null}
      {p.fecha_devolucion ? <Dato etiqueta="Devuelto" valor={textoFechaHora(p.fecha_devolucion)} /> : null}
      {p.defectuosos_devueltos ? <Dato etiqueta="Devueltos defectuosos" valor={p.defectuosos_devueltos} /> : null}
      {gestor && p.estado === 'ACTIVO' ? (
        abierto ? (
          <Fila>
            <View style={{ flex: 1 }}>
              <Campo etiqueta={`Defectuosos (de ${p.cantidad})`} value={defectuosos} onChangeText={setDefectuosos}
                keyboardType="number-pad" />
            </View>
            <View style={{ alignSelf: 'flex-end' }}>
              <Boton titulo="Confirmar" compacto cargando={devolver.enCurso}
                deshabilitado={nDef === null || nDef > p.cantidad}
                onPress={async () => {
                  if ((await devolver.ejecutar(p.id, nDef ?? 0)).ok) alDevolver();
                }} />
            </View>
          </Fila>
        ) : (
          <Boton titulo="Registrar devolución" variante="secundario" compacto onPress={() => setAbierto(true)} />
        )
      ) : null}
    </Tarjeta>
  );
}
