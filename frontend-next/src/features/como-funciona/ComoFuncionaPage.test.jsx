import { act, render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { Component as ComoFuncionaPage } from './ComoFuncionaPage.jsx'

function montar() {
  return render(
    <MemoryRouter initialEntries={['/como-funciona']}>
      <ComoFuncionaPage />
    </MemoryRouter>,
  )
}

const etapaActiva = () => {
  const recorrido = screen.getByRole('list', { name: 'Recorrido del sistema' })
  const activa = within(recorrido).getByRole('button', { current: 'step' })
  return activa.textContent
}

afterEach(() => {
  vi.useRealTimers()
  vi.unstubAllGlobals()
})

describe('Cómo funciona', () => {
  it('muestra el título principal y las secciones en orden', () => {
    montar()
    expect(screen.getByRole('heading', { level: 1, name: 'Cómo funciona GemMype' })).toBeInTheDocument()
    const titulos = screen.getAllByRole('heading', { level: 2 }).map((h) => h.textContent)
    expect(titulos).toEqual([
      'Un mensaje, paso a paso',
      'La arquitectura',
      'La conexión con WhatsApp',
      'Seguridad y privacidad',
      'Míralo funcionar con tus palabras',
    ])
  })

  it('«Paso siguiente» cambia la etapa activa y la anuncia', async () => {
    const user = userEvent.setup()
    montar()
    expect(etapaActiva()).toContain('1. WhatsApp')

    await user.click(screen.getByRole('button', { name: 'Paso siguiente' }))
    expect(etapaActiva()).toContain('2. Webhook seguro')
    expect(screen.getByRole('status')).toHaveTextContent('Paso 2 de 7: Webhook seguro.')

    await user.click(screen.getByRole('button', { name: 'Paso anterior' }))
    expect(etapaActiva()).toContain('1. WhatsApp')
  })

  it('el teléfono muestra la respuesta en la última etapa', async () => {
    const user = userEvent.setup()
    montar()
    const telefono = screen.getByRole('region', { name: /Teléfono del dueño/ })
    expect(telefono).not.toHaveTextContent('Listo, ya lo anoté')

    for (let i = 0; i < 6; i += 1) await user.click(screen.getByRole('button', { name: 'Paso siguiente' }))
    expect(telefono).toHaveTextContent('Listo, ya lo anoté: Venta 3 × Gaseosa = S/ 31.50')
    expect(screen.getByRole('button', { name: 'Paso siguiente' })).toBeDisabled()
  })

  it('cambiar de escenario cambia el mensaje del teléfono y vuelve al primer paso', async () => {
    const user = userEvent.setup()
    montar()
    const telefono = screen.getByRole('region', { name: /Teléfono del dueño/ })
    expect(telefono).toHaveTextContent('Nota de voz de 6 segundos')

    await user.click(screen.getByRole('button', { name: 'Paso siguiente' }))
    await user.click(screen.getByRole('radio', { name: 'Mensaje ambiguo: pide confirmación' }))

    expect(telefono).toHaveTextContent('Vendí 3 de esos')
    expect(telefono).not.toHaveTextContent('Nota de voz')
    expect(etapaActiva()).toContain('1. WhatsApp')
  })

  it('en el escenario ambiguo el Validador pide confirmación y no se guarda nada', async () => {
    const user = userEvent.setup()
    montar()
    await user.click(screen.getByRole('radio', { name: 'Mensaje ambiguo: pide confirmación' }))
    for (let i = 0; i < 4; i += 1) await user.click(screen.getByRole('button', { name: 'Paso siguiente' }))
    expect(screen.getByText('Pide confirmación')).toBeInTheDocument()

    await user.click(screen.getByRole('button', { name: 'Paso siguiente' }))
    expect(screen.getByText('Sin cambios')).toBeInTheDocument()
  })

  it('«Reproducir» avanza solo y se detiene en la última etapa', () => {
    vi.useFakeTimers()
    montar()
    act(() => screen.getByRole('button', { name: 'Reproducir' }).click())
    expect(etapaActiva()).toContain('1. WhatsApp')

    act(() => vi.advanceTimersByTime(3200))
    expect(etapaActiva()).toContain('2. Webhook seguro')

    for (let i = 0; i < 6; i += 1) act(() => vi.advanceTimersByTime(3200))
    expect(etapaActiva()).toContain('7. Respuesta por WhatsApp + Panel en vivo')
    expect(screen.getByRole('button', { name: 'Reproducir' })).toBeInTheDocument()
  })

  it('con prefers-reduced-motion no avanza solo y deja el control manual', async () => {
    vi.stubGlobal(
      'matchMedia',
      vi.fn(() => ({ matches: true, addEventListener: () => {}, removeEventListener: () => {} })),
    )
    const user = userEvent.setup()
    montar()
    expect(screen.getByRole('button', { name: 'Reproducir' })).toBeDisabled()
    expect(screen.getByText(/pide menos movimiento/)).toBeInTheDocument()

    await user.click(screen.getByRole('button', { name: 'Paso siguiente' }))
    expect(etapaActiva()).toContain('2. Webhook seguro')
  })

  it('el cierre enlaza al simulador y a la entrada', () => {
    montar()
    expect(screen.getByRole('link', { name: 'Probar con mi propio mensaje' })).toHaveAttribute('href', '/simulador')
    expect(screen.getByRole('link', { name: 'Ver tiendas de ejemplo' })).toHaveAttribute('href', '/entrar')
  })
})
