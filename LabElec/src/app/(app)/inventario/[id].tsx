import { router, useLocalSearchParams } from 'expo-router';
import { useState } from 'react';

import { usuariosApi } from '@/api/auth';
import { inventarioApi } from '@/api/inventario';
import type { Material } from '@/api/types';
import { useAuth } from '@/auth/AuthContext';
import { Permiso } from '@/auth/permisos';
import { entero, FormMaterial } from '@/components/FormMaterial';
import { Boton, Campo, Chips, Contenido, Dato, Estado, EstadoCarga, Fila, Seccion, Tarjeta, Texto } from '@/components/ui';
import { useAccion } from '@/hooks/useAccion';
import { useCarga } from '@/hooks/useCarga';
import { confirmar, notificar } from '@/utils/dialogos';
import { isoFecha, normalizarFecha } from '@/utils/fechas';

type Panel = 'editar' | 'defectuoso' | 'reparar' | 'reportar' | 'prestar' | null;

/** R3 · Ficha del material: modificación, baja, defectuosos, reportes y préstamos. */
export default function MaterialScreen() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const { puede } = useAuth();
  const material = useCarga(() => inventarioApi.obtener(id), [id]);
  const [panel, setPanel] = useState<Panel>(null);
  const baja = useAccion(inventarioApi.darDeBaja);

  const gestor = puede(Permiso.INVENTARIO_GESTIONAR);
  const acciones: { valor: Exclude<Panel, null>; etiqueta: string }[] = [
    ...(gestor ? [{ valor: 'editar' as const, etiqueta: 'Modificar' }] : []),
    ...(puede(Permiso.PRESTAMOS_REGISTRAR) ? [{ valor: 'prestar' as const, etiqueta: 'Prestar' }] : []),
    ...(puede(Permiso.MATERIAL_MARCAR_DEFECTUOSO) ? [{ valor: 'defectuoso' as const, etiqueta: 'Marcar defectuoso' }] : []),
    ...(gestor ? [{ valor: 'reparar' as const, etiqueta: 'Reparado' }] : []),
    ...(puede(Permiso.MATERIAL_REPORTAR_DEFECTUOSO) && !puede(Permiso.MATERIAL_MARCAR_DEFECTUOSO)
      ? [{ valor: 'reportar' as const, etiqueta: 'Reportar defecto' }]
      : []),
  ];

  function hecho(msg: string) {
    setPanel(null);
    notificar(msg);
    void material.recargar();
  }

  async function darDeBaja() {
    if (!(await confirmar('Dejará de aparecer en el inventario.', '¿Dar de baja el material?', 'Dar de baja'))) return;
    if ((await baja.ejecutar(id)).ok) router.back();
  }

  return (
    <Contenido refrescando={material.cargando && material.datos !== undefined} alRefrescar={material.recargar}>
      <EstadoCarga carga={material}>
        {(m) => (
          <>
            <Tarjeta>
              <Fila style={{ justifyContent: 'space-between' }}>
                <Texto style={{ fontWeight: '700', fontSize: 18, flex: 1 }}>{m.nombre}</Texto>
                <Estado valor={m.estado} />
              </Fila>
              {m.descripcion ? <Texto suave>{m.descripcion}</Texto> : null}
              <Dato etiqueta="Categoría" valor={m.categoria} />
              <Dato etiqueta="Ubicación" valor={m.ubicacion} />
              <Dato etiqueta="Cantidad total" valor={m.cantidad} />
              <Dato etiqueta="Disponible" valor={m.disponible} />
              <Dato etiqueta="Prestados" valor={m.prestados} />
              <Dato etiqueta="Defectuosos" valor={m.defectuosos} />
              <Dato etiqueta="Stock mínimo" valor={m.stock_minimo} />
            </Tarjeta>

            {acciones.length ? (
              <Chips opciones={acciones} valor={panel} onCambiar={setPanel} permitirNinguna />
            ) : null}

            {panel === 'editar' ? (
              <EditarMaterial material={m} alGuardar={() => hecho('Material actualizado')} />
            ) : null}
            {panel === 'defectuoso' ? (
              <PanelCantidad titulo="Unidades defectuosas" boton="Marcar como defectuosas" max={m.cantidad - m.defectuosos - m.prestados}
                conDescripcion accion={(n, d) => inventarioApi.marcarDefectuoso(m.id, n, d)} alTerminar={() => hecho('Marcado como defectuoso')} />
            ) : null}
            {panel === 'reparar' ? (
              <PanelCantidad titulo="Unidades reparadas" boton="Registrar reparación" max={m.defectuosos}
                accion={(n) => inventarioApi.reparar(m.id, n)} alTerminar={() => hecho('Reparación registrada')} />
            ) : null}
            {panel === 'reportar' ? (
              <PanelCantidad titulo="Unidades con defecto" boton="Enviar reporte" max={m.cantidad} conDescripcion descripcionObligatoria
                accion={(n, d) => inventarioApi.reportar(m.id, n, d ?? '')}
                alTerminar={() => hecho('Reporte enviado: el responsable lo revisará')} />
            ) : null}
            {panel === 'prestar' ? <Prestar material={m} alPrestar={() => hecho('Préstamo registrado')} /> : null}

            {gestor ? (
              <Boton titulo="Dar de baja" variante="peligro" icono="trash-outline" onPress={darDeBaja} cargando={baja.enCurso} />
            ) : null}
          </>
        )}
      </EstadoCarga>
    </Contenido>
  );
}

function EditarMaterial({ material, alGuardar }: { material: Material; alGuardar: () => void }) {
  const editar = useAccion(inventarioApi.editar);
  return (
    <Seccion titulo="Modificar">
      <FormMaterial inicial={material} titulo="Guardar cambios" enCurso={editar.enCurso}
        onGuardar={async (datos) => {
          if ((await editar.ejecutar(material.id, datos)).ok) alGuardar();
        }} />
    </Seccion>
  );
}

function PanelCantidad({ titulo, boton, max, conDescripcion, descripcionObligatoria, accion, alTerminar }: {
  titulo: string;
  boton: string;
  max: number;
  conDescripcion?: boolean;
  descripcionObligatoria?: boolean;
  accion: (cantidad: number, descripcion?: string) => Promise<unknown>;
  alTerminar: () => void;
}) {
  const [cantidad, setCantidad] = useState('1');
  const [descripcion, setDescripcion] = useState('');
  const ejecutar = useAccion(accion);
  const n = entero(cantidad);
  const valido = n !== null && n >= 1 && n <= max && (!descripcionObligatoria || !!descripcion.trim());

  return (
    <Seccion titulo={titulo}>
      <Campo etiqueta={`Cantidad (máx. ${max})`} value={cantidad} onChangeText={setCantidad} keyboardType="number-pad" />
      {conDescripcion ? (
        <Campo etiqueta={descripcionObligatoria ? 'Descripción del defecto' : 'Descripción (opcional)'} value={descripcion}
          onChangeText={setDescripcion} multiline />
      ) : null}
      <Boton titulo={boton} onPress={async () => {
        if (valido && (await ejecutar.ejecutar(n, descripcion.trim() || undefined)).ok) alTerminar();
      }} cargando={ejecutar.enCurso} deshabilitado={!valido} />
    </Seccion>
  );
}

function Prestar({ material, alPrestar }: { material: Material; alPrestar: () => void }) {
  const usuarios = useCarga(() => usuariosApi.listar({ activo: true }));
  const [usuarioId, setUsuarioId] = useState<string | null>(null);
  const [cantidad, setCantidad] = useState('1');
  const [devolucion, setDevolucion] = useState('');
  const prestar = useAccion(inventarioApi.prestar);
  const n = entero(cantidad);
  const fecha = devolucion ? normalizarFecha(devolucion) : null;
  const valido = !!usuarioId && n !== null && n >= 1 && n <= material.disponible && (!devolucion || !!fecha);

  return (
    <Seccion titulo="Nuevo préstamo">
      <EstadoCarga carga={usuarios}>
        {(lista) => (
          <Chips etiqueta="Para" valor={usuarioId} onCambiar={setUsuarioId}
            opciones={lista.map((u) => ({ valor: u.id, etiqueta: `${u.nombre} ${u.apellidos}` }))} />
        )}
      </EstadoCarga>
      <Campo etiqueta={`Cantidad (disponibles: ${material.disponible})`} value={cantidad} onChangeText={setCantidad}
        keyboardType="number-pad" />
      <Campo etiqueta="Devolución prevista (AAAA-MM-DD, opcional)" placeholder={isoFecha(new Date())} value={devolucion}
        onChangeText={setDevolucion} error={devolucion && !fecha ? 'Formato AAAA-MM-DD' : null} />
      <Boton titulo="Registrar préstamo" cargando={prestar.enCurso} deshabilitado={!valido}
        onPress={async () => {
          if (!valido) return;
          const r = await prestar.ejecutar({
            material_id: material.id, usuario_id: usuarioId!, cantidad: n!, fecha_devolucion_prevista: fecha,
          });
          if (r.ok) alPrestar();
        }} />
    </Seccion>
  );
}
