import * as SecureStore from 'expo-secure-store';
import { Platform } from 'react-native';

/** Guarda el JWT: cifrado con SecureStore en el móvil; localStorage en web (SecureStore no existe ahí). */
export const CLAVE_TOKEN = 'labelec.token';

const esWeb = Platform.OS === 'web';

export const tokenStorage = {
  async guardar(token: string): Promise<void> {
    if (esWeb) {
      globalThis.localStorage?.setItem(CLAVE_TOKEN, token);
    } else {
      await SecureStore.setItemAsync(CLAVE_TOKEN, token);
    }
  },

  async leer(): Promise<string | null> {
    if (esWeb) return globalThis.localStorage?.getItem(CLAVE_TOKEN) ?? null;
    return SecureStore.getItemAsync(CLAVE_TOKEN);
  },

  async borrar(): Promise<void> {
    if (esWeb) {
      globalThis.localStorage?.removeItem(CLAVE_TOKEN);
    } else {
      await SecureStore.deleteItemAsync(CLAVE_TOKEN);
    }
  },
};
