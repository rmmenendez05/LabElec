/**
 * Preparación común de los tests (jest.config → setupFilesAfterEnv).
 *  - expo-secure-store no existe fuera del móvil: se sustituye por un almacén en memoria.
 *  - fetch se sustituye en cada test con las respuestas que necesita (ver __tests__/utils/fetch.ts).
 */

const mockAlmacen = new Map<string, string>();

jest.mock('expo-secure-store', () => ({
  getItemAsync: jest.fn(async (clave: string) => mockAlmacen.get(clave) ?? null),
  setItemAsync: jest.fn(async (clave: string, valor: string) => {
    mockAlmacen.set(clave, valor);
  }),
  deleteItemAsync: jest.fn(async (clave: string) => {
    mockAlmacen.delete(clave);
  }),
}));

beforeEach(() => {
  mockAlmacen.clear();
  globalThis.fetch = jest.fn(async () => {
    throw new Error('fetch no simulado en este test');
  }) as unknown as typeof fetch;
});
