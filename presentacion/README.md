# GemMype · Presentación DevFest

El [informe sobre las MYPE en el Perú](informe-mypes-peru.md) reúne las cifras oficiales, el alcance de GemMype, la conexión con Gemini y una propuesta de piloto. La presentación consta de cuatro diapositivas: la promesa, la brecha, el paso del mensaje al registro —con una simulación local de venta y fiado— y el cierre, con el estado del prototipo, lo que falta medir y las fuentes.

## Abrir la presentación

Con Node.js 22.12 o posterior, desde la raíz del repositorio:

```powershell
cd presentacion
npm ci
npm run dev
```

Abre la URL que imprime Vite. Usa los botones, las **flechas izquierda/derecha**, **Inicio** y **Fin**. Cada diapositiva tiene un enlace directo en el fragmento de la URL. El icono de la cabecera activa pantalla completa cuando el navegador lo permite. Para exportar a PDF, usa **Imprimir** en el navegador; se incluyen las cuatro diapositivas y el resultado de la simulación.

```powershell
npm run build
npm run preview
```

Para publicar la presentación como sitio estático, sirve todo el directorio `dist/`. El despliegue integrado documentado en `main` sirve ese compilado bajo `/presentacion/` en Firebase Hosting. Después de compilar, el deck no necesita CDN, credenciales ni backend. Los enlaces a fuentes externas sí requieren internet.

## Tecnologías

- **HTML, CSS y Tailwind CSS:** contenido semántico, diseño adaptable y estilos de impresión.
- **Three.js:** órbita decorativa de la portada; se pausa al salir de ella y se sustituye por CSS si no hay WebGL o si se prefiere reducir el movimiento.
- **GSAP:** transición entre diapositivas.
- **Anime.js:** revelado de los resultados simulados. Tanto esta animación como las transiciones respetan la preferencia del sistema de reducir movimiento.
