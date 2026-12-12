export function TextoChat({ texto }) {
  const partes = String(texto ?? '').split(/(\*[^*\n]+\*|\[[^\]\n]+\])/g)
  return partes.map((parte, i) => {
    if (/^\*[^*]+\*$/.test(parte)) return <strong key={i}>{parte.slice(1, -1)}</strong>
    if (/^\[[^\]]+\]$/.test(parte)) return <span key={i} data-boton="">{parte.slice(1, -1)}</span>
    return parte
  })
}
