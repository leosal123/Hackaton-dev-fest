import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { PANEL, TIENDAS } from '../../test/datos.js'
import { montar, respuestaJson } from '../../test/montar.jsx'

function simularAncho(ancha) {
  vi.stubGlobal(
    'matchMedia',
    vi.fn((consulta) => ({ matches: ancha, media: consulta, addEventListener: vi.fn(), removeEventListener: vi.fn() })),
  )
}

async function abrirPanel() {
  montar('/entrar')
  await userEvent.type(await screen.findByLabelText('Código de acceso'), 'codigo-de-prueba')
  await userEvent.click(screen.getByRole('button', { name: 'Entrar' }))
  await userEvent.click(await screen.findByRole('link', { name: 'Bodega Doña Rosa' }))
  return screen.findByRole('heading', { name: 'Bodega Doña Rosa', level: 1 })
}

let panelRespuesta

beforeEach(() => {
  sessionStorage.clear()
  panelRespuesta = PANEL
  vi.stubGlobal('fetch', vi.fn((url) => {
    if (String(url).startsWith('/api/tiendas')) return respuestaJson(TIENDAS)
    if (String(url).startsWith('/api/panel')) return respuestaJson(panelRespuesta)
    if (String(url).startsWith('/api/salud')) return respuestaJson({ ok: true, gemini: true, modelo: 'gemini' })
    return respuestaJson({ detail: 'no' }, 404)
  }))
})
afterEach(() => vi.unstubAllGlobals())

describe('panel del dueño en el móvil', () => {
  it('sin sesión lleva a la entrada', async () => {
    montar('/panel')
    expect(await screen.findByRole('heading', { name: 'Entrar a GemMype' })).toBeInTheDocument()
  })

  it('usa pestañas Chat, Agentes y Resumen y abre en Resumen con los cuatro números', async () => {
    simularAncho(false)
    await abrirPanel()
    const pestanas = screen.getByRole('tablist', { name: 'Secciones del panel' })
    expect(within(pestanas).getAllByRole('tab').map((t) => t.textContent)).toEqual(['Chat', 'Agentes', 'Resumen'])
    expect(screen.getByRole('tab', { name: 'Resumen' })).toHaveAttribute('aria-selected', 'true')

    expect(screen.getByRole('heading', { name: 'Panel del dueño · Hoy' })).toBeInTheDocument()
    for (const etiqueta of ['Ventas', 'Gastos y compras', 'Ganancia estimada', 'Por cobrar']) {
      expect(screen.getByText(etiqueta)).toBeInTheDocument()
    }
    expect(screen.getByText('salidas de caja')).toBeInTheDocument()
    expect(screen.queryByRole('heading', { name: 'Agentes en acción' })).not.toBeInTheDocument()
  })

  it('cambia a Chat y a Agentes', async () => {
    simularAncho(false)
    await abrirPanel()

    await userEvent.click(screen.getByRole('tab', { name: 'Chat' }))
    expect(screen.getByRole('heading', { name: 'GemMype · Asistente' })).toBeInTheDocument()
    expect(screen.getByText('en línea')).toBeInTheDocument()
    expect(screen.getByText('2', { selector: 'strong' })).toBeInTheDocument()

    await userEvent.click(screen.getByRole('tab', { name: 'Agentes' }))
    expect(screen.getByRole('heading', { name: 'Agentes en acción' })).toBeInTheDocument()
    expect(screen.getByRole('heading', { name: 'Cómo probarlo' })).toBeInTheDocument()
    expect(screen.getByRole('list', { name: 'Recorrido por los agentes' })).toBeInTheDocument()
  })
})

describe('panel del dueño en pantalla ancha', () => {
  it('muestra chat, agentes y resumen a la vez, sin pestañas', async () => {
    simularAncho(true)
    await abrirPanel()
    expect(screen.queryByRole('tablist')).not.toBeInTheDocument()
    expect(screen.getByRole('heading', { name: 'GemMype · Asistente' })).toBeInTheDocument()
    expect(screen.getByRole('heading', { name: 'Agentes en acción' })).toBeInTheDocument()
    expect(screen.getByRole('heading', { name: 'Panel del dueño · Hoy' })).toBeInTheDocument()
    expect(screen.getByRole('list', { name: 'Ventas de hoy por hora' })).toBeInTheDocument()
    expect(screen.getByText('conversación de ejemplo')).toBeInTheDocument()
  })

  it('el stock bajo se dice con texto además del color', async () => {
    simularAncho(true)
    await abrirPanel()
    const fila = screen.getByRole('row', { name: /^Leche/ })
    expect(within(fila).getByText('Bajo')).toBeInTheDocument()
    const arroz = screen.getByRole('row', { name: /^Arroz/ })
    expect(within(arroz).queryByText('Bajo')).not.toBeInTheDocument()
    expect(fila.querySelector('[style]')).toBeNull()
  })

  it('copia el CSV de los movimientos al portapapeles', async () => {
    simularAncho(true)
    const escribir = vi.fn(() => Promise.resolve())
    vi.stubGlobal('navigator', { ...navigator, clipboard: { writeText: escribir } })
    await abrirPanel()

    await userEvent.click(screen.getByRole('button', { name: 'Copiar CSV' }))
    expect(escribir).toHaveBeenCalledTimes(1)
    expect(escribir.mock.calls[0][0]).toContain('"Fecha","Hora","Tipo"')
    expect(await screen.findByText('CSV copiado con 2 movimientos recientes.')).toBeInTheDocument()
  })

  it('descarga el CSV con las fórmulas neutralizadas', async () => {
    simularAncho(true)
    const blobs = []
    vi.spyOn(URL, 'createObjectURL').mockImplementation((blob) => {
      blobs.push(blob)
      return 'blob:csv'
    })
    vi.spyOn(URL, 'revokeObjectURL').mockImplementation(() => {})
    await abrirPanel()

    await userEvent.click(screen.getByRole('button', { name: 'Descargar CSV' }))
    expect(await blobs[0].text()).toContain(`"'=Luz"`)
  })

  it('muestra el teléfono de la tienda en la conversación', async () => {
    simularAncho(true)
    panelRespuesta = { ...PANEL, telefono: '+51999888777', simulada: false }
    await abrirPanel()
    expect(screen.getByText('+51999888777 · WhatsApp')).toBeInTheDocument()
  })

  it('avisa si el navegador no deja copiar', async () => {
    simularAncho(true)
    vi.stubGlobal('navigator', { ...navigator, clipboard: undefined })
    await abrirPanel()
    await userEvent.click(screen.getByRole('button', { name: 'Copiar CSV' }))
    expect(await screen.findByText(/No se pudo copiar/)).toBeInTheDocument()
  })

  it.each([81, 120, 201])('muestra S/ %i en ventas aunque las gráficas y el CSV reciban 80 filas', async (ventas) => {
    simularAncho(true)
    const escribir = vi.fn(() => Promise.resolve())
    vi.stubGlobal('navigator', { ...navigator, clipboard: { writeText: escribir } })
    const movimientos = Array.from({ length: 80 }, (_, i) => ({ ...PANEL.movimientos[0], id: `venta-${i}`, monto: 1 }))
    panelRespuesta = { ...PANEL, movimientos, kpis: { ...PANEL.kpis, ventas, movimientos: ventas } }
    await abrirPanel()

    const resumen = screen.getByRole('region', { name: 'Panel del dueño · Hoy' })
    expect(within(resumen).getByText(`${ventas}.00`)).toBeInTheDocument()
    expect(screen.getByText(/CSV incluye 80 movimientos recientes/)).toBeInTheDocument()
    expect(screen.getByText('Detalle de los movimientos recientes de hoy.')).toBeInTheDocument()
    expect(within(resumen).queryByText(/Totales parciales/)).not.toBeInTheDocument()
    await userEvent.click(within(resumen).getByRole('button', { name: 'Copiar CSV' }))
    expect(escribir.mock.calls[0][0].split('\r\n')).toHaveLength(81)
  })

  it('avisa si el total diario del servidor es parcial', async () => {
    simularAncho(true)
    panelRespuesta = { ...PANEL, kpis: { ...PANEL.kpis, parcial: true } }
    await abrirPanel()

    expect(screen.getByText(/Totales parciales de hoy/)).toBeInTheDocument()
    expect(screen.getByText('10.00')).toBeInTheDocument()
  })

  it('muestra el historial sin inventar totales si falta el campo en una respuesta anterior', async () => {
    simularAncho(true)
    panelRespuesta = { ...PANEL, kpis: undefined }
    await abrirPanel()

    expect(screen.getByText('Los totales de hoy no están disponibles.')).toBeInTheDocument()
    expect(screen.getByRole('heading', { name: 'Movimientos' })).toBeInTheDocument()
  })
})

describe('simulador con el mismo tablero', () => {
  it('lleva el sello de datos de ejemplo y no deja editar nada', async () => {
    simularAncho(true)
    montar('/simulador')
    expect(await screen.findByRole('heading', { name: 'Simulador' })).toBeInTheDocument()
    expect(screen.getAllByText('Datos de ejemplo').length).toBeGreaterThan(0)
    expect(screen.getByRole('heading', { name: 'GemMype · Asistente' })).toBeInTheDocument()
    expect(screen.getByRole('heading', { name: 'Agentes en acción' })).toBeInTheDocument()
    expect(screen.getByRole('heading', { name: 'Panel del dueño · Hoy' })).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: /Ajustar stock/ })).not.toBeInTheDocument()
    expect(screen.queryByRole('button', { name: /Registrar abono/ })).not.toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Copiar CSV' })).toBeDisabled()
  })

  it('envía un ejemplo y muestra la respuesta y los pasos de los agentes', async () => {
    simularAncho(true)
    fetch.mockImplementation((url) => {
      if (String(url).startsWith('/api/mensaje')) {
        return respuestaJson({ respuesta: 'Anotado.', intencion: 'venta', modelo: 'gemini', ms: 321, llamadas: [{ nombre: 'registrar_venta', args: '{}' }], descartadas: [] })
      }
      return respuestaJson({ ok: true, gemini: true, modelo: 'gemini' })
    })
    montar('/simulador')
    await userEvent.click(await screen.findByRole('button', { name: 'Venta' }))
    expect(await screen.findByText('Anotado.')).toBeInTheDocument()
    expect(screen.getByText('Vendí 2 leches y 1 arroz')).toBeInTheDocument()
    expect(await screen.findByRole('list', { name: 'Recorrido por los agentes' })).toBeInTheDocument()
    expect(screen.getAllByText(/321 ms/).length).toBeGreaterThan(0)
  })
})
