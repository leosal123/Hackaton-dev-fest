import { useMemo, useRef, useState } from 'react'
import { useMensaje, usePanel, useSalud } from '../../shared/api/consultas.js'
import { ErrorApi } from '../../shared/api/cliente.js'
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
]

function Simulador({ contexto, fuente, sello = 'Datos de ejemplo' }) {
  const salud = useSalud()
  const mensaje = useMensaje()
  const [texto, setTexto] = useState('')
  const [enviado, setEnviado] = useState(null)
  const [grabando, setGrabando] = useState(null)
  const [aviso, setAviso] = useState('')
  const entradaFoto = useRef(null)

  const enviar = (carga) => {
    setAviso('')
    setEnviado(carga)
    mensaje.mutate({ ...carga, contexto })
  }

  const alternarGrabacion = async () => {
    try {
      if (grabando) {
        const archivo = await grabando.detener()
        setGrabando(null)
        enviar({ archivo, origen: 'audio', vista: 'Nota de voz' })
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
      enviar({ archivo: await comprimirImagen(archivo), origen: 'imagen', vista: 'Foto de boleta' })
    } catch (e) {
      setAviso(e.message)
    }
  }

  const desactivado = mensaje.error instanceof ErrorApi && mensaje.error.status === 404
  const sinIA = salud.data && !salud.data.gemini
  const resultado = mensaje.data

  const mensajes = []
  if (enviado) {
    mensajes.push({ id: 'dueno', rol: 'dueno', texto: enviado.vista, tipo: 'texto' })
    if (mensaje.isPending) mensajes.push({ id: 'pensando', rol: 'bot', pendiente: true })
    else if (resultado) {
      const opciones = resultado.confirmacion?.opciones.map((o) => `[${o.etiqueta}]`).join(' ')
      mensajes.push({ id: 'bot', rol: 'bot', texto: opciones ? `${resultado.respuesta}\n${opciones}` : resultado.respuesta, tipo: 'texto' })
    }
  }

  const panelEjemplo = useMemo(
    () => ({ inventario: contexto.inventario, fiados: contexto.fiados, movimientos: [], alertas: [], chat: [], traza: [] }),
    [contexto],
  )

  const pie = (
    <div className={propios.pie}>
      <fieldset className={propios.ejemplos}>
        <legend className="solo-lectores">Ejemplos rápidos</legend>
        {ESCENARIOS.map((e) => (
          <button
            key={e.etiqueta}
            type="button"
            className={propios.chip}
            disabled={mensaje.isPending}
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
          <Button variante="secundario" tamano="icono" aria-label="Foto de boleta" onClick={() => entradaFoto.current?.click()} disabled={mensaje.isPending}>
            <Icono nombre="camara" />
          </Button>
          <Button
            variante={grabando ? 'primario' : 'secundario'}
            tamano="icono"
            aria-label={grabando ? 'Detener y enviar la nota de voz' : 'Nota de voz'}
            onClick={alternarGrabacion}
            disabled={mensaje.isPending}
            aria-pressed={Boolean(grabando)}
          >
            <Icono nombre="microfono" />
          </Button>
          <Button type="submit" tamano="icono" aria-label="Enviar" ocupado={mensaje.isPending} disabled={!texto.trim()}>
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
        <Badge estado="propuesta">{sello}</Badge>
      </header>
      <Aviso tono="validador" icono="escudo">Simulación: no se guarda nada en ninguna tienda.</Aviso>
      {sinIA && <Aviso tono="stock">El servidor no tiene configurada la clave de Gemini: el simulador no podrá responder.</Aviso>}
      {salud.isError && <Aviso tono="stock">No hay conexión con el servidor de GemMype.</Aviso>}
      {mensaje.isError && (
        <Aviso tono="stock" icono="error" role="alert">
          {desactivado ? 'El simulador está apagado en este servidor (ENABLE_DEMO_API).' : mensaje.error.message}
        </Aviso>
      )}

      <Tablero
        chat={<Chat mensajes={mensajes} enLinea={!salud.isError} vacio="Elige un ejemplo o escribe un mensaje para empezar." pie={pie} />}
        agentes={
          <>
            <AgentesAccion
              pendiente={mensaje.isPending}
              pasos={resultado && enviado ? pasosDeMensaje(resultado, enviado.origen) : null}
              detalle={resultado ? `Intención: ${resultado.intencion || '—'} · ${resultado.modelo} · ${resultado.ms} ms` : null}
              vacio="Cuando envíes un mensaje verás aquí qué hizo cada agente, paso a paso."
              pie={
                resultado?.boleta ? (
                  <Card rol="percepcion" aria-label="Boleta leída">
                    <p><strong>{resultado.boleta.comercio}</strong> · total S/ {resultado.boleta.total.toFixed(2)}</p>
                    <p>{resultado.boleta.resumen}</p>
                  </Card>
                ) : null
              }
            />
            <ComoProbarlo pasos={COMO_PROBARLO} />
          </>
        }
        resumen={<PanelDueno panel={panelEjemplo} soloLectura ejemplo sello={sello} />}
      />
    </div>
  )
}
