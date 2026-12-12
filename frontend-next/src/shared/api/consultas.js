import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useEffect } from 'react'
import { cabecerasDe } from '../sesion/almacen.js'
import { useSesion } from '../sesion/SesionContext.jsx'
import { ErrorApi } from './cliente.js'
import { intervaloDeRespaldo, useEnVivo, fijarEnVivo } from './enVivo.js'
import { enviarComando, enviarMensaje, obtenerPanel, obtenerTiendas, obtenerSalud } from './endpoints.js'
import { conectarEventos, rutaEventos } from './eventos.js'

const visible = () => typeof document === 'undefined' || document.visibilityState === 'visible'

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
    const clave = ['panel', huella, tienda ?? null]
    return conectarEventos({
      ruta: rutaEventos(tienda),
      cabeceras: cabecerasDe(sesion),
      alEvento: () => cliente.invalidateQueries({ queryKey: clave }),
      alConexion: fijarEnVivo,
    })
  }, [activo, sesion, tienda, huella, cliente])
}

export function usePanel(tienda) {
  const { sesion, huella, cabeceras, salir } = useSesion()
  const enVivo = useEnVivo()
  useEventos(tienda, Boolean(sesion))
  const consulta = useQuery({
    queryKey: ['panel', huella, tienda ?? null],
    queryFn: () => obtenerPanel(cabeceras, tienda),
    enabled: Boolean(sesion),
    refetchInterval: (q) => intervaloDeRespaldo(enVivo, Boolean(q.state.error), visible()),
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
  return useMutation({
    mutationFn: (comando) => enviarComando(cabeceras, tienda, comando),
    onMutate: async (comando) => {
      await cliente.cancelQueries({ queryKey: clave })
      const anterior = cliente.getQueryData(clave)
      if (anterior && !anterior.vacio) cliente.setQueryData(clave, aplicarOptimista(anterior, comando))
      return { anterior }
    },
    onSuccess: (panel) => cliente.setQueryData(clave, panel),
    onError: (error, _comando, contexto) => {
      if (error instanceof ErrorApi && error.status === 409) return
      if (contexto?.anterior) cliente.setQueryData(clave, contexto.anterior)
      if (error instanceof ErrorApi && error.status === 401) salir()
    },
    onSettled: () => cliente.invalidateQueries({ queryKey: clave }),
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
