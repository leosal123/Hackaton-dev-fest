import { Link } from 'react-router'
import { Button } from '../shared/ui/Button.jsx'
import { Empty } from '../shared/ui/Empty.jsx'

export function NoEncontrada() {
  return (
    <Empty icono="aviso" titulo="Página no encontrada" nivel="h1">
      <p>La dirección no existe o ya cambió de lugar.</p>
      <Button as={Link} to="/" variante="secundario">
        Volver al panel
      </Button>
    </Empty>
  )
}
