import { Alert, Platform } from 'react-native';

/** Muestra un mensaje (Alert en el móvil, window.alert en web). */
export function notificar(mensaje: string, titulo = 'LabElec'): void {
  if (Platform.OS === 'web') {
    globalThis.alert?.(mensaje);
  } else {
    Alert.alert(titulo, mensaje);
  }
}

/** Pide confirmación. Resuelve true si el usuario acepta. */
export function confirmar(mensaje: string, titulo = 'Confirmar', aceptar = 'Aceptar'): Promise<boolean> {
  if (Platform.OS === 'web') {
    return Promise.resolve(globalThis.confirm?.(mensaje) ?? false);
  }
  return new Promise((resolve) => {
    Alert.alert(titulo, mensaje, [
      { text: 'Cancelar', style: 'cancel', onPress: () => resolve(false) },
      { text: aceptar, style: 'destructive', onPress: () => resolve(true) },
    ], { cancelable: true, onDismiss: () => resolve(false) });
  });
}
