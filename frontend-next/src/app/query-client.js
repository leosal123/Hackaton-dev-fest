import { QueryClient } from '@tanstack/react-query'
import { createSyncStoragePersister } from '@tanstack/query-sync-storage-persister'
import { ErrorApi } from '../shared/api/cliente.js'

export const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 2_000,
      gcTime: 30 * 60_000,
      refetchOnWindowFocus: true,
      retry: (intentos, error) => !(error instanceof ErrorApi && [401, 403, 404, 422, 429].includes(error.status)) && intentos < 3,
      retryDelay: (intento) => Math.min(15_000, 1_000 * 1.6 ** intento),
    },
    mutations: { retry: false },
  },
})

export function claveCache(huella) {
  return `gemmype:cache:${huella || 'anon'}`
}

export function crearPersister(huella) {
  return createSyncStoragePersister({
    storage: typeof window === 'undefined' ? undefined : window.sessionStorage,
    key: claveCache(huella),
    throttleTime: 1_000,
  })
}
