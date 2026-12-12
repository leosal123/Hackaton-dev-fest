/* GemMype · Panel en vivo.
   · Dueño de tienda: enlace personal (#t=…) que ve SOLO su tienda. Lo recibe escribiendo «panel» por WhatsApp.
   · Equipo / jurado: código (#k=…) que ve todas las tiendas y puede abrir cada una.
   El código viaja en el fragmento de la URL, que el navegador nunca envía al servidor. */
const { useState, useEffect, useRef } = React;
const html = htm.bind(React.createElement);

const fmt = (n) => 'S/ ' + (Number(n) || 0).toLocaleString('es-PE', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const hora = (ts) => new Date(ts).toLocaleTimeString('es-PE', { hour: '2-digit', minute: '2-digit' });
const esHoy = (ts) => new Date(ts).toDateString() === new Date().toDateString();
function hace(ts, ahora) {
  if (!ts) return 'sin actividad';
  const s = Math.max(0, Math.round(((ahora || Date.now()) - ts) / 1000));
  if (s < 60) return 'ahora';
  if (s < 3600) return `hace ${Math.floor(s / 60)} min`;
  if (s < 86400) return `hace ${Math.floor(s / 3600)} h`;
  return `hace ${Math.floor(s / 86400)} d`;
}
const ORIGEN = { voz: ['🎤', 'Nota de voz'], foto: ['📷', 'Foto'], texto: ['💬', 'Texto'], boton: ['🔘', 'Botón'], boleta: ['🧾', 'Boleta'] };

/* ---------- Acceso y datos ---------- */
const SK = 'gemmype_panel_auth';
const leerAuth = () => { try { return JSON.parse(sessionStorage.getItem(SK) || 'null'); } catch { return null; } };
/* Caché de datos: claves «gemmype_cache:<tipo>:<hash>:<ruta>». Se borra entera al cambiar de credencial,
   al recibir 401/404 y al salir, para que nadie vea datos de otro dueño. */
const CACHE = 'gemmype_cache:';
function limpiarCache() {
  try {
    const borrar = [];
    for (let i = 0; i < sessionStorage.length; i++) { const k = sessionStorage.key(i); if (k && k.startsWith(CACHE)) borrar.push(k); }
    borrar.forEach((k) => sessionStorage.removeItem(k));
  } catch { /* sin almacenamiento */ }
}
const guardarAuth = (a) => { limpiarCache(); sessionStorage.setItem(SK, JSON.stringify(a)); };

/* Huella corta no reversible de la credencial (8 hex de SHA-256) para la clave de caché; nunca se guarda la credencial. */
async function huella(valor) {
  if (!(window.crypto && crypto.subtle)) return null;
  const b = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(valor));
  return Array.from(new Uint8Array(b).slice(0, 4)).map((x) => x.toString(16).padStart(2, '0')).join('');
}

async function api(auth, ruta) {
  const cab = auth.tipo === 't' ? { 'X-Panel-Token': auth.valor } : { 'X-Panel-Clave': auth.valor };
  const r = await fetch(ruta, { headers: cab, cache: 'no-store' });
  if (!r.ok) { const e = new Error('http'); e.status = r.status; throw e; }
  return r.json();
}

/* Consulta periódica. Se pausa con la pestaña oculta y espacia los reintentos si se cae la red.
   La última respuesta se guarda en la pestaña para seguir mostrando datos sin conexión. */
function usePoll(ruta, auth, ms, alErrorAcceso) {
  const [d, setD] = useState(null);
  const [enLinea, setEnLinea] = useState(true);
  const [desdeCache, setDesdeCache] = useState(false);
  useEffect(() => {
    setD(null); setEnLinea(true); setDesdeCache(false);
    if (!ruta || !auth) return;
    let vivo = true, t, espera = ms, llave = null;
    const tick = async () => {
      if (!vivo) return;
      if (document.hidden) { t = setTimeout(tick, 1000); return; }
      try {
        const datos = await api(auth, ruta);
        if (!vivo) return;
        setD(datos); setEnLinea(true); setDesdeCache(false); espera = ms;
        if (llave) { try { sessionStorage.setItem(llave, JSON.stringify(datos)); } catch { /* cuota llena */ } }
      } catch (e) {
        if (!vivo) return;
        if (e.status === 401 || e.status === 429 || e.status === 404) { alErrorAcceso(e.status); if (e.status !== 429) return; }
        setEnLinea(false); espera = Math.min(espera * 1.6, 15000);
      }
      if (vivo) t = setTimeout(tick, espera);
    };
    (async () => {
      try {
        const h = await huella(auth.valor);
        if (h) {
          llave = CACHE + auth.tipo + ':' + h + ':' + ruta;
          const c = sessionStorage.getItem(llave);
          if (vivo && c) { setD(JSON.parse(c)); setDesdeCache(true); }
        }
      } catch { /* sin caché */ }
      if (vivo) tick();
    })();
    return () => { vivo = false; clearTimeout(t); };
  }, [ruta, auth && auth.tipo, auth && auth.valor]);
  return { d, enLinea, desdeCache };
}

/* ---------- Texto de WhatsApp ---------- */
const negrita = (s) => s.split(/(\*[^*\n]+\*)/).map((p, i) => (/^\*[^*\n]+\*$/.test(p) ? html`<b key=${i}>${p.slice(1, -1)}</b>` : p));
function Texto({ t }) {
  return t.split('\n').map((linea, i) => {
    if (/^\[[^\]]+\](\s·\s\[[^\]]+\])*$/.test(linea))
      return html`<div key=${i}>${linea.split(' · ').map((x, j) => html`<span class="wa-btn" key=${j}>${x.slice(1, -1)}</span>`)}</div>`;
    if (linea.startsWith('⚠️ No se pudo entregar')) return html`<div class="nodeliv" key=${i}>${linea}</div>`;
    return html`<div key=${i}>${linea === '' ? html`<br />` : negrita(linea)}</div>`;
  });
}

/* ---------- CSV (neutraliza fórmulas: el texto viene de mensajes de clientes y de la IA) ---------- */
function exportarCSV(d) {
  const celda = (v) => { let s = String(v ?? ''); if (/^[=+\-@\t\r]/.test(s)) s = "'" + s; return '"' + s.replace(/"/g, '""') + '"'; };
  const filas = [['Fecha', 'Hora', 'Tipo', 'Descripción', 'Monto (S/)', 'Ganancia (S/)', 'Origen']];
  d.movimientos.slice().reverse().forEach((m) => {
    const f = new Date(m.ts);
    filas.push([f.toLocaleDateString('es-PE'), f.toLocaleTimeString('es-PE'), m.tipo, m.descripcion, (m.monto || 0).toFixed(2), (m.margen || 0).toFixed(2), m.origen]);
  });
  const csv = '﻿' + filas.map((r) => r.map(celda).join(',')).join('\r\n');
  const url = URL.createObjectURL(new Blob([csv], { type: 'text/csv;charset=utf-8' }));
  const a = document.createElement('a');
  a.href = url; a.download = `gemmype-movimientos-${new Date().toISOString().slice(0, 10)}.csv`; a.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

/* ---------- Piezas de una tienda ---------- */
function Telefono({ d, nuevos }) {
  const caja = useRef(null);
  const ultimo = d.chat.length ? d.chat[d.chat.length - 1].id : '';
  useEffect(() => { if (caja.current) caja.current.scrollTop = caja.current.scrollHeight; }, [d.chat.length, ultimo]);
  const nombre = d.perfil.nombre || 'Dueño del negocio';
  return html`<div class="phone">
    <div class="phone-head"><div class="avatar">${nombre[0].toUpperCase()}</div>
      <div><b>${nombre}</b><span>${d.telefono ? d.telefono + ' · ' : ''}${d.simulada ? 'conversación de ejemplo' : 'WhatsApp real'}</span></div></div>
    <div class="msgs" ref=${caja}>
      ${d.chat.length === 0 && html`<div class="sys">Esperando el primer mensaje…</div>`}
      ${d.chat.map((m) => html`<div key=${m.id} class=${'b ' + (m.rol === 'dueno' ? 'yo' : 'bot') + (nuevos.has(m.id) ? ' nuevo' : '')}>
        <${Texto} t=${m.texto} /><div class="meta">${hora(m.ts)}</div></div>`)}
    </div>
  </div>`;
}

function Agentes({ traza }) {
  const t = traza[0];
  if (!t) return html`<div class="card"><h2>Agentes en acción</h2><div class="empty">Cuando llegue un mensaje, aquí verás qué hizo cada agente con él.</div></div>`;
  const [ic, nombre] = ORIGEN[t.origen] || ORIGEN.texto;
  const acciones = t.llamadas.filter((c) => c.nombre !== 'responder');
  const retraso = (i) => ({ animationDelay: i * 0.35 + 's' });
  return html`<div>
    <div class="card" key=${t.id}>
      <h2>Agentes en acción <span class="badge muted">${hora(t.ts)}</span></h2>
      <div class="step" style=${retraso(0)}><div class="ic">${ic}</div><div><b>Entrada</b> <span class="who">· WhatsApp Cloud API</span>
        <div class="d">${nombre} recibido y verificado (firma de Meta).</div></div></div>
      <div class="step" style=${retraso(1)}><div class="ic">👁️</div><div><b>Percepción multimodal</b> <span class="who">· ${t.modelo}</span>
        <div class="d">${t.transcripcion ? '«' + t.transcripcion + '»' : 'Texto interpretado directamente.'}</div></div></div>
      <div class="step" style=${retraso(2)}><div class="ic">🧠</div><div><b>Orquestador</b> <span class="who">· Function Calling · ${t.ms} ms · intención: ${t.intencion}</span>
        ${acciones.length === 0 && html`<div class="d">Sin acciones sobre la base de datos.</div>`}
        ${acciones.map((c, i) => html`<code key=${i} class="code">${c.nombre}(${c.args})</code>`)}
        ${t.descartadas.map((x, i) => html`<div key=${'d' + i} class="alert" style=${{ marginTop: '6px' }}>Validación descartó: ${x}</div>`)}</div></div>
      <div class="step" style=${retraso(3)}><div class="ic">🗄️</div><div><b>Persistencia</b> <span class="who">· Firestore (southamerica-east1)</span>
        <div class="d">Estado del negocio actualizado y respuesta enviada por WhatsApp.</div></div></div>
    </div>
    ${traza.length > 1 && html`<div class="card"><h2>Mensajes anteriores</h2>
      ${traza.slice(1).map((x) => html`<div key=${x.id} class="trace-old"><span>${hora(x.ts)}</span>
        <span>${(ORIGEN[x.origen] || ORIGEN.texto)[0]} ${x.intencion} · ${x.llamadas.filter((c) => c.nombre !== 'responder').length} acción(es)</span><span>${x.ms} ms</span></div>`)}</div>`}
  </div>`;
}

function kpisHoy(d) {
  const hoy = d.movimientos.filter((m) => esHoy(m.ts));
  const s = (tipos) => hoy.filter((m) => tipos.includes(m.tipo)).reduce((a, m) => a + (m.monto || 0), 0);
  return { ventas: s(['venta', 'fiado']), credito: s(['fiado']), gastos: s(['gasto', 'compra']),
    margen: hoy.filter((m) => m.tipo === 'venta' || m.tipo === 'fiado').reduce((a, m) => a + (m.margen || 0), 0),
    porCobrar: Object.values(d.fiados).reduce((a, v) => a + v, 0) };
}

function PorHora({ d }) {
  const hoy = d.movimientos.filter((m) => esHoy(m.ts) && (m.tipo === 'venta' || m.tipo === 'fiado'));
  if (hoy.length === 0) return html`<div class="card"><h2>Ventas por hora (hoy)</h2><div class="empty">Sin ventas todavía.</div></div>`;
  const porHora = {};
  hoy.forEach((m) => { const h = new Date(m.ts).getHours(); porHora[h] = (porHora[h] || 0) + m.monto; });
  const hs = Object.keys(porHora).map(Number);
  const ini = Math.max(0, Math.min(...hs) - 1), fin = Math.min(23, Math.max(...hs) + 1);
  const rango = []; for (let h = ini; h <= fin; h++) rango.push(h);
  const max = Math.max(...rango.map((h) => porHora[h] || 0), 1), ancho = 300 / rango.length;
  return html`<div class="card"><h2>Ventas por hora (hoy)</h2>
    <svg class="chart" viewBox="0 0 300 96" role="img" aria-label="Ventas de hoy por hora">
      ${rango.map((h, i) => { const v = porHora[h] || 0, alto = (v / max) * 68;
        return html`<g key=${h}><rect x=${i * ancho + 3} y=${78 - alto} width=${Math.max(ancho - 6, 2)} height=${Math.max(alto, v ? 2 : 0)} rx="3"><title>${h}:00 · ${fmt(v)}</title></rect>
          <text x=${i * ancho + ancho / 2} y="92">${h}h</text></g>`; })}
    </svg></div>`;
}

function Dashboard({ d, nuevos, parte }) {
  const k = kpisHoy(d);
  const inv = Object.entries(d.inventario);
  const ventasProd = {};
  d.movimientos.filter((m) => esHoy(m.ts) && m.producto && d.inventario[m.producto] && (m.tipo === 'venta' || m.tipo === 'fiado'))
    .forEach((m) => { ventasProd[m.producto] = (ventasProd[m.producto] || 0) + m.monto; });
  const top = Object.entries(ventasProd).sort((a, b) => b[1] - a[1]).slice(0, 5);
  const maxV = Math.max(1, ...top.map((t) => t[1]));
  const maxStock = Math.max(1, ...inv.map(([, p]) => Math.max(p.stock, p.minimo * 2)));
  const bajo = (p) => p.minimo > 0 && p.stock <= p.minimo;

  if (parte === 'kpis') return html`<div class="card"><h2>Panel del dueño · hoy</h2><div class="kpis">
      <div class="kpi"><span>Ventas</span><b>${fmt(k.ventas)}</b><small>${fmt(k.credito)} fiado</small></div>
      <div class="kpi r"><span>Gastos y compras</span><b>${fmt(k.gastos)}</b><small>salidas de caja</small></div>
      <div class="kpi g"><span>Ganancia estimada</span><b>${fmt(k.margen)}</b><small>precio − costo</small></div>
      <div class="kpi w"><span>Por cobrar</span><b>${fmt(k.porCobrar)}</b><small>${Object.keys(d.fiados).length} clientes</small></div></div></div>`;
  if (parte === 'alertas') return d.alertas.length === 0 ? null : html`<div class="card"><h2>Alertas del negocio</h2>
      <div style=${{ display: 'grid', gap: '6px' }}>${d.alertas.slice(0, 5).map((a) => html`<div key=${a.id} class="alert">⚠️ ${a.texto}</div>`)}</div></div>`;
  if (parte === 'ventasprod') return html`<div class="card"><h2>Ventas por producto (hoy)</h2>
      ${top.length === 0 ? html`<div class="empty">Sin ventas aún.</div>` : top.map(([key, v]) => html`<div key=${key} class="hbar"><span>${d.inventario[key].nombre}</span><div class="track"><i style=${{ width: (v / maxV) * 100 + '%' }}></i></div><span class="num">${fmt(v)}</span></div>`)}</div>`;
  if (parte === 'fiados') return html`<div class="card"><h2>Fiados (cuentas por cobrar)</h2>
      ${Object.keys(d.fiados).length === 0 ? html`<div class="empty">Nadie debe.</div>` : Object.entries(d.fiados).sort((a, b) => b[1] - a[1]).map(([c, v]) => html`<div key=${c} class="mv" style=${{ gridTemplateColumns: '24px 1fr auto' }}><span>👤</span><span>${c}</span><span class="num">${fmt(v)}</span></div>`)}</div>`;
  if (parte === 'inventario') return html`<div class="card"><h2>Inventario <span class="badge muted">${inv.length} productos</span></h2>
      ${inv.length === 0 ? html`<div class="empty">Aún sin productos. Se irán creando con tus mensajes.</div>` : html`<table>
        <thead><tr><th>Producto</th><th>Stock</th><th></th><th>Precio</th></tr></thead>
        <tbody>${inv.map(([key, p]) => html`<tr key=${key + ':' + p.stock} class=${nuevos.has('inv:' + key) ? 'flash' : ''}>
          <td>${p.nombre}<br /><small style=${{ color: 'var(--muted)' }}>${p.unidad}</small></td>
          <td><b>${p.stock}</b> ${bajo(p) && html`<span class="badge low">bajo</span>`}</td>
          <td><div class=${'bar' + (bajo(p) ? ' low' : '')}><i style=${{ width: Math.min(100, (p.stock / maxStock) * 100) + '%' }}></i></div></td>
          <td>${fmt(p.precio)}</td></tr>`)}</tbody></table>`}</div>`;
  if (parte === 'historial') return html`<div class="card"><h2>Historial auditable
      <button class="btn" onClick=${() => exportarCSV(d)} disabled=${d.movimientos.length === 0}>⬇ Exportar CSV</button></h2>
      ${d.movimientos.length === 0 && html`<div class="empty">Sin movimientos todavía.</div>`}
      <div class="list">${d.movimientos.slice(0, 40).map((m) => html`<div key=${m.id} class=${'mv' + (nuevos.has(m.id) ? ' nuevo' : '')}>
        <span class=${'tag t-' + m.tipo}>${m.tipo}</span>
        <span>${m.descripcion}<small>${esHoy(m.ts) ? 'Hoy' : new Date(m.ts).toLocaleDateString('es-PE')} ${hora(m.ts)} · vía ${m.origen}</small></span>
        <span class="num">${m.monto ? fmt(m.monto) : '—'}</span></div>`)}</div>
      <div class="empty" style=${{ marginTop: '6px', fontSize: '11.5px' }}>Se exportan los últimos ${Math.min(80, d.movimientos.length)} movimientos.</div></div>`;
  return null;
}

function Tienda({ d }) {
  const [tab, setTab] = useState('resumen');
  const [nuevos, setNuevos] = useState(new Set());
  const prev = useRef(null);
  useEffect(() => {
    const ids = new Set([...d.chat.map((x) => x.id), ...d.movimientos.map((x) => x.id)]);
    const inv = {}; Object.entries(d.inventario).forEach(([k, p]) => { inv[k] = p.stock; });
    const fr = new Set();
    if (prev.current) {
      ids.forEach((id) => { if (!prev.current.ids.has(id)) fr.add(id); });
      Object.entries(inv).forEach(([k, s]) => { if (prev.current.inv[k] !== undefined && prev.current.inv[k] !== s) fr.add('inv:' + k); });
    }
    prev.current = { ids, inv }; setNuevos(fr);
  }, [d]);
  const pestanas = [['resumen', 'Resumen'], ['chat', 'WhatsApp'], ['agentes', 'Agentes IA'], ['inventario', 'Inventario'], ['historial', 'Historial']];
  return html`<div class="tienda" data-tab=${tab}>
    ${d.simulada && html`<div class="banner sim">Tienda simulada: datos de ejemplo para mostrar cómo escala GemMype con varias tiendas.</div>`}
    ${d.perfil.etapa !== 'listo' && !d.simulada && html`<div class="banner">El dueño está configurando su negocio por WhatsApp (rubro y nombre)…</div>`}
    <div class="tabs" role="tablist">${pestanas.map(([k, t]) => html`<button key=${k} role="tab" aria-selected=${tab === k} class=${tab === k ? 'on' : ''} onClick=${() => setTab(k)}>${t}</button>`)}</div>
    <div class="cols">
      <div class="col"><section class="sec" data-sec="chat"><${Telefono} d=${d} nuevos=${nuevos} /></section></div>
      <div class="col">
        <section class="sec" data-sec="agentes"><${Agentes} traza=${d.traza} /></section>
        <section class="sec o4" data-sec="resumen"><${Dashboard} d=${d} nuevos=${nuevos} parte="ventasprod" /></section>
        <section class="sec o5" data-sec="resumen"><${Dashboard} d=${d} nuevos=${nuevos} parte="fiados" /></section>
      </div>
      <div class="col">
        <section class="sec o1" data-sec="resumen"><${Dashboard} d=${d} nuevos=${nuevos} parte="kpis" /></section>
        <section class="sec o2" data-sec="resumen"><${Dashboard} d=${d} nuevos=${nuevos} parte="alertas" /></section>
        <section class="sec o3" data-sec="resumen"><${PorHora} d=${d} /></section>
        <section class="sec" data-sec="inventario"><${Dashboard} d=${d} nuevos=${nuevos} parte="inventario" /></section>
        <section class="sec" data-sec="historial"><${Dashboard} d=${d} nuevos=${nuevos} parte="historial" /></section>
      </div>
    </div></div>`;
}

/* ---------- Todas las tiendas (equipo / jurado) ---------- */
function Todas({ datos, abrir }) {
  const { tiendas, totales, config, ahora } = datos;
  const previo = useRef({}); const [pulsos, setPulsos] = useState(new Set());
  useEffect(() => {
    const p = new Set();
    tiendas.forEach((t) => { if (previo.current[t.id] !== undefined && previo.current[t.id] !== t.ultima) p.add(t.id); previo.current[t.id] = t.ultima; });
    setPulsos(p);
  }, [datos]);
  return html`<div>
    <div class="totales">
      <div class="tot"><span>Tiendas</span><b>${totales.tiendas}</b><small>${totales.simuladas} simuladas · ${totales.tiendas - totales.simuladas} reales</small></div>
      <div class="tot"><span>Ventas de hoy</span><b>${fmt(totales.ventas_hoy)}</b><small>sumando todas las tiendas</small></div>
      <div class="tot"><span>Movimientos</span><b>${totales.movimientos}</b><small>registrados por los agentes</small></div>
      <div class="tot"><span>Tope por tienda</span><b>${config.cuota_dia}</b><small>mensajes al día (cuida el costo de IA)</small></div>
    </div>
    <div class="tiendas">
      ${tiendas.length === 0 && html`<div class="card"><div class="empty">Aún no hay tiendas registradas.</div></div>`}
      ${tiendas.map((t) => html`<button key=${t.id} class=${'tienda-card' + (pulsos.has(t.id) ? ' pulso' : '')} onClick=${() => abrir(t.id)}>
        <div class="fila"><h3>${t.nombre}</h3></div>
        <div class="fila">${t.rubro_nombre && html`<span class="badge ok">${t.rubro_nombre}</span>`}
          ${t.simulada && html`<span class="badge sim">simulada</span>`}
          ${t.etapa !== 'listo' && html`<span class="badge muted">configurando</span>`}
          ${t.stock_bajo > 0 && html`<span class="badge low">${t.stock_bajo} con stock bajo</span>`}</div>
        <div class="venta">${fmt(t.kpis.ventas)}<small>ventas de hoy · ${fmt(t.kpis.por_cobrar)} por cobrar</small></div>
        <div class="pie2"><span>${t.movimientos} movimientos</span><span>${hace(t.ultima, ahora)}</span></div>
      </button>`)}
    </div>
    <div class="card"><h2>Cómo escala GemMype</h2>
      <div class="flujo"><span class="p">WhatsApp</span><span class="a">→</span><span class="p">Cloud Run · FastAPI</span><span class="a">→</span><span class="p">Gemini · Function Calling</span><span class="a">→</span><span class="p">Firestore</span><span class="a">→</span><span class="p">Panel React</span></div>
      <div class="escala">
        <div><b>Un despliegue, todas las tiendas</b>Un solo servicio en Cloud Run atiende a todos los dueños y escala según el tráfico. No se instala nada por tienda.</div>
        <div><b>Alta en dos mensajes</b>El dueño escribe «hola», elige su rubro y el nombre de su negocio. GemMype carga el catálogo de su rubro y empieza a anotar.</div>
        <div><b>Cada tienda, su propio espacio</b>Un documento por tienda en Firestore (inventario, fiados, historial). El dueño solo ve el suyo.</div>
        <div><b>Su panel con un mensaje</b>Escribiendo «panel» recibe un enlace personal firmado que vence en 7 días y se puede revocar con «panel nuevo».</div>
        <div><b>Costos bajo control</b>Tope de ${config.cuota_dia} mensajes diarios por tienda${config.registro_abierto ? ' y máximo de ' + config.max_tiendas + ' tiendas en el registro abierto' : ''}.${config.registro_abierto ? '' : ' Registro por invitación (lista cerrada) mientras dura la demo.'}</div>
        <div><b>Funciona con mala señal</b>Este panel abre sin conexión (service worker) y conserva lo último que vio hasta que vuelva la red.</div>
      </div></div>
  </div>`;
}

/* ---------- Acceso ---------- */
function Entrada({ error, alEntrar }) {
  const [v, setV] = useState('');
  return html`<div class="card login">
    <div class="logo" style=${{ margin: '0 auto 10px', width: '44px', height: '44px' }}>G</div>
    <h2 style=${{ justifyContent: 'center', fontSize: '15px' }}>Panel en vivo de GemMype</h2>
    <form onSubmit=${(e) => { e.preventDefault(); if (v.trim()) alEntrar(v.trim()); }}>
      <input type="password" autocomplete="off" placeholder="Código del equipo" aria-label="Código del equipo" value=${v} onInput=${(e) => setV(e.target.value)} />
      <div class="err" role="alert">${error}</div>
      <button class="btn primary" type="submit">Entrar</button>
    </form>
    <div class="nota">¿Eres dueño de una tienda? Escribe <b>panel</b> a GemMype por WhatsApp y recibirás tu enlace personal.</div>
  </div>`;
}

/* ---------- Aplicación ---------- */
function App() {
  const [auth, setAuth] = useState(undefined);
  const [error, setError] = useState('');
  const [sel, setSel] = useState(null);
  const [tema, setTema] = useState(localStorage.getItem('gemmype_tema') || '');

  useEffect(() => {
    const m = location.hash.match(/[#&](t|k)=([^&]+)/);
    if (m) { guardarAuth({ tipo: m[1], valor: decodeURIComponent(m[2]) }); history.replaceState(null, '', location.pathname); }
    setAuth(leerAuth());
  }, []);
  useEffect(() => { if (tema) document.documentElement.setAttribute('data-theme', tema); else document.documentElement.removeAttribute('data-theme'); }, [tema]);

  const salir = () => { limpiarCache(); sessionStorage.clear(); setSel(null); setAuth(null); setError(''); };
  const alErrorAcceso = (estado) => {
    if (estado === 429) { setError('Demasiados intentos. Espera un minuto.'); return; }
    sessionStorage.removeItem(SK); limpiarCache();
    setError(auth && auth.tipo === 't' ? 'Este enlace venció o fue reemplazado. Escribe «panel» a GemMype por WhatsApp para recibir uno nuevo.' : 'Código incorrecto.');
    setAuth(null);
  };

  const admin = auth && auth.tipo === 'k';
  const lista = usePoll(admin && !sel ? '/api/tiendas' : null, auth, 4000, alErrorAcceso);
  const tienda = usePoll(auth ? (auth.tipo === 't' ? '/api/panel' : sel ? '/api/panel?tienda=' + encodeURIComponent(sel) : null) : null, auth, 2500, alErrorAcceso);

  if (auth === undefined) return null;
  const actual = sel || auth?.tipo === 't' ? tienda : lista;
  const contexto = !auth ? '' : (sel || auth.tipo === 't') ? (tienda.d && !tienda.d.vacio ? `${tienda.d.perfil.nombre || 'Tienda'} · ${tienda.d.perfil.rubro_nombre || ''}` : 'Cargando…') : 'Todas las tiendas';
  return html`<div>
    <header class="top">
      <div class="brand"><div class="logo">G</div><div><h1>GemMype</h1><small>${contexto || 'Copiloto operativo para Mypes'}</small></div></div>
      <div class="stack"><span class="chip">WhatsApp Cloud API</span><span class="chip">Gemini</span><span class="chip">Cloud Run</span><span class="chip">Firestore</span></div>
      <div class="controls">
        ${admin && sel && html`<button class="btn" onClick=${() => setSel(null)}>← Todas las tiendas</button>`}
        ${auth && html`<span class=${'live' + (actual.enLinea ? '' : ' off')}><i></i>${actual.enLinea ? 'En vivo' : 'Sin conexión'}</span>`}
        <button class="btn icon" aria-label="Cambiar tema claro u oscuro" title="Tema" onClick=${() => setTema((t) => { const n = t === 'dark' ? 'light' : 'dark'; localStorage.setItem('gemmype_tema', n); return n; })}>◐</button>
        ${auth && html`<button class="btn" onClick=${salir}>Salir</button>`}
      </div>
    </header>
    <main class="page">
      ${!auth ? html`<${Entrada} error=${error} alEntrar=${(v) => { setError(''); const a = { tipo: 'k', valor: v }; guardarAuth(a); setAuth(a); }} />` : html`
        ${actual.desdeCache && html`<div class="banner off">Mostrando lo último que viste. Reconectando…</div>`}
        ${!actual.desdeCache && !actual.enLinea && html`<div class="banner off">Sin conexión: se muestran los últimos datos recibidos. Se reconecta solo.</div>`}
        ${error && html`<div class="banner off">${error}</div>`}
        ${!actual.d ? html`<div class="card"><div class="empty">Conectando…</div></div>`
          : admin && !sel ? html`<${Todas} datos=${actual.d} abrir=${setSel} />`
          : actual.d.vacio ? html`<div class="card"><h2>Esperando datos</h2><div class="empty">Aún no hay mensajes. Escribe al WhatsApp de GemMype para empezar y esto se llenará solo.</div></div>`
          : html`<${Tienda} key=${actual.d.id} d=${actual.d} />`}`}
      <div class="pie">GemMype · hecho con Gemini, Cloud Run y Firestore · demo de hackathon</div>
    </main>
  </div>`;
}
ReactDOM.createRoot(document.getElementById('root')).render(html`<${App} />`);
if ('serviceWorker' in navigator) navigator.serviceWorker.register('/sw.js').catch(() => {});
