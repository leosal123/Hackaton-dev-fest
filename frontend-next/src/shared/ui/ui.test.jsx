import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { useState } from 'react'
import { describe, expect, it } from 'vitest'
import { Badge } from './Badge.jsx'
import { Barra } from './Barra.jsx'
import { Card } from './Card.jsx'
import { Importe } from './Importe.jsx'
import { Tabs } from './Tabs.jsx'

const opciones = [
  { id: 'hoy', etiqueta: 'Hoy' },
  { id: 'fiados', etiqueta: 'Fiados' },
  { id: 'stock', etiqueta: 'Stock' },
]

function TabsControladas() {
  const [valor, setValor] = useState('hoy')
  return (
    <Tabs etiqueta="Vista" valor={valor} onCambio={setValor} opciones={opciones}>
      <p>Contenido de {valor}</p>
    </Tabs>
  )
}

describe('componentes base', () => {
  it('Badge nombra el estado con texto e icono, no solo con color', () => {
    const { container } = render(<Badge estado="descartada" />)
    expect(screen.getByText('Descartada')).toBeInTheDocument()
    expect(container.querySelector('svg')).not.toBeNull()
  })

  it('Card con rol muestra la pestaña con su nombre', () => {
    render(<Card rol="stock">Arroz Costeño 5 kg</Card>)
    expect(screen.getByText('Stock bajo')).toBeInTheDocument()
  })

  it('Importe muestra soles con cifras tabulares y avisa los negativos', () => {
    const { container } = render(<Importe valor={-48.5} />)
    expect(container).toHaveTextContent('S/48.50negativo')
    expect(container.firstChild.className).toMatch(/importe/)
  })

  it('Tabs se opera con flechas y mantiene un solo tab en el orden de tabulación', async () => {
    render(<TabsControladas />)
    await userEvent.tab()
    expect(screen.getByRole('tab', { name: 'Hoy' })).toHaveFocus()

    await userEvent.keyboard('{ArrowRight}')
    expect(screen.getByRole('tab', { name: 'Fiados' })).toHaveFocus()
    expect(screen.getByRole('tab', { name: 'Fiados' })).toHaveAttribute('aria-selected', 'true')
    expect(screen.getByRole('tabpanel')).toHaveTextContent('Contenido de fiados')

    await userEvent.keyboard('{End}')
    expect(screen.getByRole('tab', { name: 'Stock' })).toHaveFocus()
    await userEvent.keyboard('{ArrowRight}')
    expect(screen.getByRole('tab', { name: 'Hoy' })).toHaveFocus()
  })
})

describe('Barra', () => {
  it('se dibuja con pasos de 10 % y sin estilos en línea', () => {
    const { container } = render(<Barra valor={0.37} tono="stock" />)
    const relleno = container.querySelector('[data-paso]')
    expect(relleno).toHaveAttribute('data-paso', '4')
    expect(container.querySelector('[style]')).toBeNull()
  })

  it('acota los valores fuera de rango', () => {
    const { container } = render(<Barra valor={3} />)
    expect(container.querySelector('[data-paso]')).toHaveAttribute('data-paso', '10')
  })
})
