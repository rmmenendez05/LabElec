import { router } from 'expo-router';

import { inventarioApi } from '@/api/inventario';
import { FormMaterial } from '@/components/FormMaterial';
import { Contenido } from '@/components/ui';
import { useAccion } from '@/hooks/useAccion';

/** R3 · Alta de material. */
export default function NuevoMaterialScreen() {
  const crear = useAccion(inventarioApi.crear);
  return (
    <Contenido>
      <FormMaterial titulo="Dar de alta" enCurso={crear.enCurso}
        onGuardar={async (datos) => {
          const r = await crear.ejecutar(datos);
          if (r.ok) router.replace({ pathname: '/inventario/[id]', params: { id: r.valor.id } });
        }} />
    </Contenido>
  );
}
