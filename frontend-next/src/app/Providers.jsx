import { PersistQueryClientProvider } from '@tanstack/react-query-persist-client'
import { SesionProvider } from '../shared/sesion/SesionContext.jsx'
import { persister, queryClient } from './query-client.js'

const borrarCache = () => {
  queryClient.clear()
  persister.removeClient()
}

export function Providers({ children }) {
  return (
    <PersistQueryClientProvider
      client={queryClient}
      persistOptions={{
        persister,
        maxAge: 30 * 60_000,
        buster: 'v1',
        dehydrateOptions: { shouldDehydrateQuery: (q) => q.state.status === 'success' && q.queryKey[0] !== 'salud' },
      }}
    >
      <SesionProvider alSalir={borrarCache}>{children}</SesionProvider>
    </PersistQueryClientProvider>
  )
}
