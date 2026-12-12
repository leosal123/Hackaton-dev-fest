import { recargar } from './recargar.js'

export function PantallaError() {
  return (
    <div role="alert">
      <h1>No se pudo cargar esta sección</h1>
      <p>Revisa tu conexión e inténtalo de nuevo.</p>
      <button type="button" onClick={recargar}>
        Reintentar
      </button>
    </div>
  )
}
