import { Button } from '../shared/ui/Button.jsx'
import { Empty } from '../shared/ui/Empty.jsx'
import { recargar } from './recargar.js'

export function PantallaError() {
  return (
    <Empty role="alert" icono="aviso" rol="stock" titulo="No se pudo cargar esta sección" nivel="h1">
      <p>Revisa tu conexión e inténtalo de nuevo.</p>
      <Button onClick={recargar}>Reintentar</Button>
    </Empty>
  )
}
