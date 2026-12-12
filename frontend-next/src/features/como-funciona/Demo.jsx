import { useEffect, useState } from 'react'
import { Button } from '../../shared/ui/Button.jsx'
import { Icono } from '../../shared/ui/Icono.jsx'
import { DetalleEtapa } from './DetalleEtapa.jsx'
import { ESCENARIOS } from './escenarios.js'
import { ETAPAS, ULTIMO_PASO, anunciar } from './etapas.js'
import { Telefono } from './Telefono.jsx'
import { useMenosMovimiento } from './useMenosMovimiento.js'
import estilos from './Demo.module.css'

const PAUSA_MS = 3200

const ESTADO_ETAPA = {
  hecha: { icono: 'ok', texto: 'Hecha' },
  actual: { icono: 'curso', texto: 'Ahora' },
  pendiente: { icono: 'omitido', texto: 'Pendiente' },
}

export function Demo() {
  const [escenarioId, setEscenarioId] = useState(ESCENARIOS[0].id)
  const [paso, setPaso] = useState(0)
  const [reproduciendo, setReproduciendo] = useState(false)
  const menosMovimiento = useMenosMovimiento()

  const escenario = ESCENARIOS.find((e) => e.id === escenarioId)
  const activo = reproduciendo && !menosMovimiento && paso < ULTIMO_PASO

  useEffect(() => {
    if (!activo) return undefined
    const temporizador = setTimeout(() => setPaso((p) => p + 1), PAUSA_MS)
    return () => clearTimeout(temporizador)
  }, [activo, paso])

  const elegirEscenario = (id) => {
    setEscenarioId(id)
    setPaso(0)
    setReproduciendo(false)
  }

  const ir = (indice) => {
    setReproduciendo(false)
    setPaso(indice)
  }

  const alternarReproduccion = () => {
    if (activo) {
      setReproduciendo(false)
      return
    }
    if (paso >= ULTIMO_PASO) setPaso(0)
    setReproduciendo(true)
  }

  const etapa = ETAPAS[paso]

  return (
    <div className={estilos.demo}>
      <div className={estilos.controles}>
        <fieldset className={estilos.escenarios}>
          <legend>Escenario</legend>
          {ESCENARIOS.map((e) => (
            <label key={e.id} className={estilos.opcion}>
              <input
                type="radio"
                name="escenario"
                value={e.id}
                checked={e.id === escenarioId}
                onChange={() => elegirEscenario(e.id)}
              />
              {e.nombre}
            </label>
          ))}
        </fieldset>
        <div className={estilos.acciones}>
          <Button
            variante="primario"
            onClick={alternarReproduccion}
            disabled={menosMovimiento}
            aria-describedby={menosMovimiento ? 'demo-menos-movimiento' : undefined}
          >
            {activo ? 'Pausar' : 'Reproducir'}
          </Button>
          <Button variante="secundario" onClick={() => ir(paso - 1)} disabled={paso === 0}>
            Paso anterior
          </Button>
          <Button variante="secundario" onClick={() => ir(paso + 1)} disabled={paso === ULTIMO_PASO}>
            Paso siguiente
          </Button>
        </div>
        {menosMovimiento && (
          <p id="demo-menos-movimiento" className={estilos.nota}>
            Tu dispositivo pide menos movimiento, así que la reproducción automática está apagada. Avanza con «Paso
            siguiente».
          </p>
        )}
        <output className={estilos.anuncio}>
          <strong>
            Paso {paso + 1} de {ETAPAS.length}: {etapa.nombre}.
          </strong>{' '}
          {anunciar(escenario, paso)}
        </output>
      </div>

      <div className={estilos.escena}>
        <Telefono escenario={escenario} paso={paso} />
        <ol className={estilos.etapas} aria-label="Recorrido del sistema">
          {ETAPAS.map((e, i) => {
            const situacion = i < paso ? 'hecha' : i === paso ? 'actual' : 'pendiente'
            const estado = ESTADO_ETAPA[situacion]
            return (
              <li key={e.id} className={estilos.etapa} data-tono={e.tono} data-situacion={situacion}>
                <button
                  type="button"
                  className={estilos.cabezaEtapa}
                  aria-current={situacion === 'actual' ? 'step' : undefined}
                  onClick={() => ir(i)}
                >
                  <span className={estilos.numero}>
                    <Icono nombre={e.icono} tamano={20} />
                  </span>
                  <span className={estilos.titulo}>
                    <strong>
                      {i + 1}. {e.nombre}
                    </strong>
                    <span>{e.corto}</span>
                  </span>
                  <span className={estilos.situacion}>
                    <Icono nombre={estado.icono} tamano={16} />
                    {estado.texto}
                  </span>
                </button>
                {situacion === 'actual' && <DetalleEtapa etapa={e} escenario={escenario} />}
              </li>
            )
          })}
        </ol>
      </div>
      <p className={estilos.nota}>
        Ejemplo con una bodega de muestra: productos, nombres y montos son ilustrativos y no se guarda nada.
      </p>
    </div>
  )
}
