import { PersistQueryClientProvider } from '@tanstack/react-query-persist-client'
import { useMemo } from 'react'
import { SesionProvider, useSesion } from '../shared/sesion/SesionContext.jsx'
import { crearPersister, queryClient } from './query-client.js'

const borrarCache = (clave) => {
  queryClient.clear()
  try {
    if (clave) sessionStorage.removeItem(clave)
    sessionStorage.removeItem('gemmype:cache')
  } catch {
    return
  }
}

function CacheDeSesion({ children }) {
  const { huella } = useSesion()
  const persister = useMemo(() => crearPersister(huella), [huella])
  return (
    <PersistQueryClientProvider
      client={queryClient}
      persistOptions={{
        persister,
        maxAge: 30 * 60_000,
        buster: huella ?? 'anon',
        dehydrateOptions: { shouldDehydrateQuery: (q) => q.state.status === 'success' && q.queryKey[0] !== 'salud' },
      }}
    >
      {children}
    </PersistQueryClientProvider>
  )
}

export function Providers({ children }) {
  return (
    <SesionProvider alSalir={borrarCache}>
      <CacheDeSesion>{children}</CacheDeSesion>
    </SesionProvider>
  )
}
