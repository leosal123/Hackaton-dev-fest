try {
  var guardado = localStorage.getItem('gemmype-tema')
  var meta = document.querySelector('meta[name="color-scheme"]')
  if (meta && (guardado === 'light' || guardado === 'dark')) meta.content = guardado
} catch (error) {
  void error
}
