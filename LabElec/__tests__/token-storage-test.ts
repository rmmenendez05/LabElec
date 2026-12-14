import * as SecureStore from 'expo-secure-store';

import { CLAVE_TOKEN, tokenStorage } from '@/auth/tokenStorage';

describe('tokenStorage (móvil: SecureStore)', () => {
  it('guarda, lee y borra el token cifrado', async () => {
    await expect(tokenStorage.leer()).resolves.toBeNull();
    await tokenStorage.guardar('jwt-123');
    expect(SecureStore.setItemAsync).toHaveBeenCalledWith(CLAVE_TOKEN, 'jwt-123');
    await expect(tokenStorage.leer()).resolves.toBe('jwt-123');
    await tokenStorage.borrar();
    await expect(tokenStorage.leer()).resolves.toBeNull();
  });
});
