import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useEffect } from 'react'
import { cabecerasDe } from '../sesion/almacen.js'
import { useSesion } from '../sesion/SesionContext.jsx'
import { ErrorApi } from './cliente.js'
import { intervaloDeRespaldo, useEnVivo, fijarEnVivo } from './enVivo.js'
import { enviarComando, enviarMensaje, obtenerPanel, obtenerTiendas, obtenerSalud } from './endpoints.js'
import { incorporarTrama, reiniciarEjecuciones } from './ejecuciones.js'
import { conectarEventos, rutaEventos } from './eventos.js'

const visible = () => typeof document === 'undefined' || document.visibilityState === 'visible'
const escrituras = new WeakMap()

export function nuevaClaveIdempotencia() {
  const uuid = globalThis.crypto?.randomUUID?.()
  if (uuid && /^[A-Za-z0-9_-]{8,64}$/.test(uuid)) return uuid
  const bytes = globalThis.crypto.getRandomValues(new Uint8Array(16))
  return Array.from(bytes, (b) => b.toString(16).padStart(2, '0')).join('')
}

export function reintentarComando(fallos, error) {
  return error instanceof ErrorApi && error.status === 0 && fallos < 2
}

function idEscritura(huella, tienda) {
  return `${huella ?? ''}:${tienda ?? ''}`
}

function slotEscritura(cliente, id) {
  let mapa = escrituras.get(cliente)
  if (!mapa) {
    mapa = new Map()
    escrituras.set(cliente, mapa)
  }
  let slot = mapa.get(id)
  if (!slot) {
    slot = { enCurso: 0, epoca: 0 }
    mapa.set(id, slot)
  }
  return slot
}

function empezarEscritura(cliente, id) {
  const slot = slotEscritura(cliente, id)
  slot.enCurso += 1
  slot.epoca += 1
}

function terminarEscritura(cliente, id) {
  const slot = slotEscritura(cliente, id)
  slot.enCurso = Math.max(0, slot.enCurso - 1)
  slot.epoca += 1
}

function escrituraEnCurso(cliente, id) {
  return slotEscritura(cliente, id).enCurso > 0
}

function epocaDe(cliente, id) {
  return slotEscritura(cliente, id).epoca
}

function datosVigentes(cliente, clave, datos, id, marca) {
  if (escrituraEnCurso(cliente, id) || epocaDe(cliente, id) !== marca) return cliente.getQueryData(clave) ?? datos
  return datos
}

function useSalirSi401(error, salir) {
  const vencida = error instanceof ErrorApi && error.status === 401
  useEffect(() => {
    if (vencida) salir()
  }, [vencida, salir])
}

function useEventos(tienda, activo) {
  const { sesion, huella } = useSesion()
  const cliente = useQueryClient()
  useEffect(() => {
    if (!activo || !sesion) return undefined
    reiniciarEjecuciones()
    const clave = ['panel', huella, tienda ?? null]
    return conectarEventos({
      ruta: rutaEventos(tienda),
      cabeceras: cabecerasDe(sesion),
      alEvento: (evento) => {
        incorporarTrama(evento)
        if (escrituraEnCurso(cliente, idEscritura(huella, tienda))) return
        cliente.invalidateQueries({ queryKey: clave })
      },
      alConexion: fijarEnVivo,
    })
  }, [activo, sesion, tienda, huella, cliente])
}

export function usePanel(tienda) {
  const { sesion, huella, cabeceras, salir } = useSesion()
  const cliente = useQueryClient()
  const enVivo = useEnVivo()
  const id = idEscritura(huella, tienda)
  const clave = ['panel', huella, tienda ?? null]
  useEventos(tienda, Boolean(sesion))
  const consulta = useQuery({
    queryKey: clave,
    queryFn: async () => {
      const marca = epocaDe(cliente, id)
      const datos = await obtenerPanel(cabeceras, tienda)
      return datosVigentes(cliente, clave, datos, id, marca)
    },
    enabled: Boolean(sesion),
    refetchInterval: (q) => (escrituraEnCurso(cliente, id) ? false : intervaloDeRespaldo(enVivo, Boolean(q.state.error), visible())),
  })
  useSalirSi401(consulta.error, salir)
  return consulta
}

export function useTiendas() {
  const { tipo, huella, cabeceras, salir } = useSesion()
  const consulta = useQuery({
    queryKey: ['tiendas', huella],
    queryFn: () => obtenerTiendas(cabeceras),
    enabled: tipo === 'equipo',
    refetchInterval: (q) => (q.state.error ? 15_000 : visible() ? 4_000 : false),
  })
  useSalirSi401(consulta.error, salir)
  return consulta
}

export const useSalud = () => useQuery({ queryKey: ['salud'], queryFn: obtenerSalud, refetchInterval: 30_000, retry: 1 })

export function useComando(tienda) {
  const { huella, cabeceras, salir } = useSesion()
  const cliente = useQueryClient()
  const clave = ['panel', huella, tienda ?? null]
  const id = idEscritura(huella, tienda)
  return useMutation({
    mutationKey: ['comando', huella, tienda ?? null],
    retry: reintentarComando,
    retryDelay: 0,
    mutationFn: async (comando) => {
      try {
        return await enviarComando(cabeceras, tienda, comando)
      } catch (error) {
        if (error instanceof ErrorApi && error.status === 409) return null
        throw error
      }
    },
    onMutate: async (comando) => {
      empezarEscritura(cliente, id)
      await cliente.cancelQueries({ queryKey: clave })
      const anterior = cliente.getQueryData(clave)
      if (anterior && !anterior.vacio) cliente.setQueryData(clave, aplicarOptimista(anterior, comando))
      return { anterior }
    },
    onSuccess: (panel) => {
      if (panel) cliente.setQueryData(clave, panel)
    },
    onError: (error, _comando, contexto) => {
      if (contexto?.anterior) cliente.setQueryData(clave, contexto.anterior)
      if (error instanceof ErrorApi && error.status === 401) salir()
    },
    onSettled: () => {
      terminarEscritura(cliente, id)
      cliente.invalidateQueries({ queryKey: clave })
    },
  })
}

export function aplicarOptimista(panel, { tipo, datos }) {
  if (tipo === 'ajustar_stock' && panel.inventario[datos.producto]) {
    return { ...panel, inventario: { ...panel.inventario, [datos.producto]: { ...panel.inventario[datos.producto], stock: datos.stock } } }
  }
  if (tipo === 'registrar_abono' && datos.cliente in panel.fiados) {
    const fiados = { ...panel.fiados }
    const resto = Math.round((fiados[datos.cliente] - datos.monto) * 100) / 100
    if (resto <= 0) delete fiados[datos.cliente]
    else fiados[datos.cliente] = resto
    const por_cobrar = Math.round(Object.values(fiados).reduce((suma, monto) => suma + monto, 0) * 100) / 100
    return { ...panel, fiados, kpis: panel.kpis && { ...panel.kpis, por_cobrar } }
  }
  return panel
}

export const useMensaje = () => useMutation({ mutationFn: enviarMensaje })
