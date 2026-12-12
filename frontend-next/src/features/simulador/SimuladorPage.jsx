import { useEffect, useRef, useState } from 'react'
import { usePanel, useSalud } from '../../shared/api/consultas.js'
import { ErrorApi } from '../../shared/api/cliente.js'
import { enviarMensaje } from '../../shared/api/endpoints.js'
import { pasosDeMensaje } from '../../shared/negocio/pipeline.js'
import { useSesion } from '../../shared/sesion/SesionContext.jsx'
import { Aviso } from '../../shared/ui/Aviso.jsx'
import { Badge } from '../../shared/ui/Badge.jsx'
import { Button } from '../../shared/ui/Button.jsx'
import { Card } from '../../shared/ui/Card.jsx'
import { Icono } from '../../shared/ui/Icono.jsx'
import { Marca } from '../../shared/ui/Marca.jsx'
import estilos from '../../shared/ui/Pagina.module.css'
import { AgentesAccion, ComoProbarlo } from '../panel/AgentesAccion.jsx'
import { Chat } from '../panel/Chat.jsx'
import { PanelDueno } from '../panel/PanelDueno.jsx'
import panelEstilos from '../panel/Panel.module.css'
import { Tablero } from '../panel/Tablero.jsx'
import { archivoDeItem, guardarCola, haySenal, leerCola, PASOS_EN_COLA, prepararItem } from './cola.js'
import { CATALOGO_EJEMPLO, ESCENARIOS } from './escenarios.js'
import { comprimirImagen, iniciarGrabacion } from './medios.js'
import propios from './Simulador.module.css'

export function Component() {
  const { tipo } = useSesion()
  return tipo === 'dueno' ? <ConCatalogoPropio /> : <Simulador contexto={CATALOGO_EJEMPLO} fuente="una bodega de ejemplo" />
}

function ConCatalogoPropio() {
  const { data } = usePanel()
  const propio = data && !data.vacio && Object.keys(data.inventario).length > 0
  return propio ? (
    <Simulador contexto={{ inventario: data.inventario, fiados: data.fiados }} fuente="el catálogo de tu tienda" sello="Catálogo de tu tienda" />
  ) : (
    <Simulador contexto={CATALOGO_EJEMPLO} fuente="una bodega de ejemplo" />
  )
}

const COMO_PROBARLO = [
  'Toca un ejemplo rápido o escribe como lo harías por WhatsApp: «Vendí 3 aceites y fié 2 fideos a Don Pedro».',
  'También puedes mandar una nota de voz con el micrófono o una foto de boleta con la cámara.',
  'Mira cómo trabaja cada agente en la columna del medio. Nada se guarda en ninguna tienda.',
  'Pulsa «Con señal» para cortar la conexión, envía mensajes y vuelve a conectarte: la cola se manda sola a la API.',
]

function textoDe(resultado) {
  const opciones = resultado.confirmacion?.opciones?.map((o) => `[${o.etiqueta}]`).join(' ')
  return opciones ? `${resultado.respuesta}\n${opciones}` : resultado.respuesta
}

function burbujaEnCola(item) {
  return { id: item.id, rol: 'dueno', texto: item.vista, tipo: 'texto', estado: 'en_cola' }
}

function Simulador({ contexto, fuente, sello = 'Datos de ejemplo' }) {
  const salud = useSalud()
  const [texto, setTexto] = useState('')
  const [grabando, setGrabando] = useState(null)
  const [aviso, setAviso] = useState('')
  const [error, setError] = useState(null)
  const [ocupado, setOcupado] = useState(false)
  const [cola, setCola] = useState(leerCola)
  const [sinSenal, setSinSenal] = useState(false)
  const [navegadorEnLinea, setNavegadorEnLinea] = useState(() => navigator.onLine !== false)
  const [conversacion, setConversacion] = useState(() => leerCola().map(burbujaEnCola))
  const [fase, setFase] = useState('idle')
  const [ultimo, setUltimo] = useState(null)
  const entradaFoto = useRef(null)
  const colaRef = useRef(cola)
  const contextoRef = useRef(contexto)
  const reloj = useRef(false)
  const querer = useRef(true)
  const senal = haySenal({ sinSenal, navegadorEnLinea })

  useEffect(() => {
    colaRef.current = cola
    contextoRef.current = contexto
  })

  const publicarCola = (siguiente) => {
    colaRef.current = siguiente
    guardarCola(siguiente)
    setCola(siguiente)
  }

  useEffect(() => {
    const subir = () => setNavegadorEnLinea(true)
    const bajar = () => setNavegadorEnLinea(false)
    window.addEventListener('online', subir)
    window.addEventListener('offline', bajar)
    return () => {
      window.removeEventListener('online', subir)
      window.removeEventListener('offline', bajar)
    }
  }, [])

  const despachar = async (item, { yaEnChat }) => {
    if (yaEnChat) {
      setConversacion((c) => c.map((m) => (m.id === item.id ? { ...m, estado: 'enviado', tipo: 'texto' } : m)))
    } else {
      setConversacion((c) => [...c, { id: item.id, rol: 'dueno', texto: item.vista, tipo: 'texto', estado: 'enviado' }])
    }
    const pendiente = `${item.id}:pendiente`
    setConversacion((c) => [...c, { id: pendiente, rol: 'bot', pendiente: true }])
    setFase('enviando')
    try {
      const resultado = await enviarMensaje({
        texto: item.texto,
        archivo: archivoDeItem(item),
        contexto: contextoRef.current,
      })
      setUltimo({ resultado, origen: item.origen })
      setFase('resultado')
      setError(null)
      setConversacion((c) => c.filter((m) => m.id !== pendiente).concat({ id: `${item.id}:bot`, rol: 'bot', texto: textoDe(resultado), tipo: 'texto' }))
    } catch (e) {
      setError(e)
      setFase('idle')
      setConversacion((c) => c.filter((m) => m.id !== pendiente))
      throw e
    }
  }

  useEffect(() => {
    if (!senal) {
      querer.current = true
      return undefined
    }
    if (!querer.current || reloj.current || colaRef.current.length === 0) return undefined
    const lote = colaRef.current
    let vivo = true
    let empezo = false
    reloj.current = true
    querer.current = false
    const correr = async () => {
      await Promise.resolve()
      if (!vivo) return
      empezo = true
      const ids = new Set(lote.map((item) => item.id))
      publicarCola(colaRef.current.filter((item) => !ids.has(item.id)))
      setOcupado(true)
      setConversacion((c) => [
        ...c,
        { id: `sys-${lote[0].id}`, rol: 'bot', texto: `Conexión recuperada · enviando ${lote.length} mensaje(s) en cola`, tipo: 'texto' },
      ])
      const restantes = []
      try {
        for (let i = 0; i < lote.length; i += 1) {
          if (!vivo) {
            restantes.push(...lote.slice(i))
            break
          }
          try {
            await despachar(lote[i], { yaEnChat: true })
          } catch (e) {
            if (!(e instanceof ErrorApi) || e.status === 0) restantes.push(...lote.slice(i))
            break
          }
          if (!vivo) {
            restantes.push(...lote.slice(i + 1))
            break
          }
        }
      } finally {
        if (restantes.length) publicarCola([...restantes, ...colaRef.current])
        reloj.current = false
        setOcupado(false)
      }
    }
    correr()
    return () => {
      vivo = false
      if (!empezo) {
        reloj.current = false
        querer.current = true
      }
    }
  }, [senal])

  const enviar = async (carga) => {
    setAviso('')
    const item = await prepararItem({ id: crypto.randomUUID(), ...carga })
    if (!haySenal({ sinSenal, navegadorEnLinea }) || reloj.current) {
      publicarCola([...colaRef.current, item])
      setConversacion((c) => [...c, burbujaEnCola(item)])
      setFase('cola')
      setUltimo(null)
      return
    }
    setOcupado(true)
    try {
      await despachar(item, { yaEnChat: false })
    } catch {
      return
    } finally {
      setOcupado(false)
    }
  }

  const alternarGrabacion = async () => {
    try {
      if (grabando) {
        const archivo = await grabando.detener()
        setGrabando(null)
        await enviar({ archivo, origen: 'audio', vista: 'Nota de voz' })
      } else {
        setGrabando(await iniciarGrabacion())
      }
    } catch (e) {
      setGrabando(null)
      setAviso(e.message || 'No se pudo usar el micrófono.')
    }
  }

  const elegirFoto = async (evento) => {
    const archivo = evento.target.files?.[0]
    evento.target.value = ''
    if (!archivo) return
    try {
      await enviar({ archivo: await comprimirImagen(archivo), origen: 'imagen', vista: 'Foto de boleta' })
    } catch (e) {
      setAviso(e.message)
    }
  }

  const desactivado = error instanceof ErrorApi && error.status === 404
  const sinIA = salud.data && !salud.data.gemini
  const mensajes = conversacion.map((m) => (m.estado === 'en_cola' ? { ...m, tipo: 'en cola' } : m))
  const pasos = fase === 'cola' ? PASOS_EN_COLA : ultimo ? pasosDeMensaje(ultimo.resultado, ultimo.origen) : null
  const etiquetaSenal = `${senal ? 'Con señal' : 'Sin señal'}${cola.length ? ` · ${cola.length} en cola` : ''}`

  const pie = (
    <div className={propios.pie}>
      <fieldset className={propios.ejemplos}>
        <legend className="solo-lectores">Ejemplos rápidos</legend>
        {ESCENARIOS.map((e) => (
          <button
            key={e.etiqueta}
            type="button"
            className={propios.chip}
            disabled={ocupado}
            onClick={() => enviar({ texto: e.texto, origen: 'texto', vista: e.texto })}
          >
            {e.etiqueta}
          </button>
        ))}
      </fieldset>
      <form
        className={propios.caja}
        onSubmit={(e) => {
          e.preventDefault()
          const limpio = texto.trim()
          if (!limpio) return
          enviar({ texto: limpio, origen: 'texto', vista: limpio })
          setTexto('')
        }}
      >
        <label className={propios.campo}>
          <span className="solo-lectores">Mensaje</span>
          <textarea rows={2} maxLength={1000} enterKeyHint="send" autoComplete="off" value={texto} onChange={(e) => setTexto(e.target.value)} placeholder="Ej.: vendí 3 aceites y fié 2 fideos a Don Pedro" />
        </label>
        <div className={propios.botones}>
          <Button variante="secundario" tamano="icono" aria-label="Foto de boleta" onClick={() => entradaFoto.current?.click()} disabled={ocupado}>
            <Icono nombre="camara" />
          </Button>
          <Button
            variante={grabando ? 'primario' : 'secundario'}
            tamano="icono"
            aria-label={grabando ? 'Detener y enviar la nota de voz' : 'Nota de voz'}
            onClick={alternarGrabacion}
            disabled={ocupado}
            aria-pressed={Boolean(grabando)}
          >
            <Icono nombre="microfono" />
          </Button>
          <Button type="submit" tamano="icono" aria-label="Enviar" ocupado={ocupado} disabled={!texto.trim()}>
            <Icono nombre="enviar" />
          </Button>
        </div>
        <input ref={entradaFoto} type="file" accept="image/*" capture="environment" hidden onChange={elegirFoto} />
      </form>
      {aviso && <Aviso tono="stock" role="alert">{aviso}</Aviso>}
    </div>
  )

  return (
    <div className={estilos.pagina}>
      <header className={panelEstilos.cabecera}>
        <Marca tamano={44} />
        <div className={panelEstilos.cabeceraTexto}>
          <h1>Simulador</h1>
          <p className={estilos.subtitulo}>
            Escribe como lo haría el dueño por WhatsApp y mira qué hace cada agente. Usa {fuente}.
          </p>
        </div>
        <Button variante={senal ? 'secundario' : 'primario'} aria-pressed={!senal} onClick={() => setSinSenal((cortada) => (senal ? true : !cortada))}>
          {etiquetaSenal}
        </Button>
        <Badge estado="propuesta">{sello}</Badge>
      </header>
      <Aviso tono="validador" icono="escudo">Simulación: no se guarda nada en ninguna tienda.</Aviso>
      {sinIA && <Aviso tono="stock">El servidor no tiene configurada la clave de Gemini: el simulador no podrá responder.</Aviso>}
      {salud.isError && <Aviso tono="stock">No hay conexión con el servidor de GemMype.</Aviso>}
      {error && (
        <Aviso tono="stock" icono="error" role="alert">
          {desactivado ? 'El simulador está apagado en este servidor (ENABLE_DEMO_API).' : error.message}
        </Aviso>
      )}

      <Tablero
        chat={<Chat mensajes={mensajes} enLinea={senal && !salud.isError} vacio="Elige un ejemplo o escribe un mensaje para empezar." pie={pie} />}
        agentes={
          <>
            <AgentesAccion
              pendiente={ocupado}
              pasos={pasos}
              detalle={ultimo && fase === 'resultado' ? `Intención: ${ultimo.resultado.intencion || '—'} · ${ultimo.resultado.modelo} · ${ultimo.resultado.ms} ms` : null}
              vacio="Cuando envíes un mensaje verás aquí qué hizo cada agente, paso a paso."
              pie={
                ultimo?.resultado.boleta && fase === 'resultado' ? (
                  <Card rol="percepcion" aria-label="Boleta leída">
                    <p><strong>{ultimo.resultado.boleta.comercio}</strong> · total S/ {ultimo.resultado.boleta.total.toFixed(2)}</p>
                    <p>{ultimo.resultado.boleta.resumen}</p>
                  </Card>
                ) : null
              }
            />
            <ComoProbarlo pasos={COMO_PROBARLO} />
          </>
        }
        resumen={<PanelDueno panel={panelEjemplo(contexto)} soloLectura ejemplo sello={sello} />}
      />
    </div>
  )
}

function panelEjemplo(contexto) {
  return { inventario: contexto.inventario, fiados: contexto.fiados, movimientos: [], alertas: [], chat: [], traza: [] }
}
