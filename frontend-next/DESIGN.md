---
name: GemMype
description: Panel de una tienda peruana rotulado como una cajonera de ferretería, con verde WhatsApp para el dueño y azul Gemini solo para la IA.
colors:
  marca: "oklch(0.45 0.095 165)"
  fondo: "oklch(0.965 0.008 95)"
  superficie: "oklch(0.995 0.004 95)"
  texto: "oklch(0.22 0.02 160)"
  stock: "oklch(0.45 0.17 30)"
  fiado: "oklch(0.42 0.086 85)"
  ganancia: "oklch(0.43 0.107 155)"
  percepcion: "oklch(0.43 0.07 205)"
  orquestador: "oklch(0.44 0.17 268)"
  validador: "oklch(0.44 0.17 350)"
  persistencia: "oklch(0.42 0.09 55)"
typography:
  rotulo:
    fontFamily: "Barlow Condensed, Arial Narrow, system-ui, sans-serif"
    fontSize: "1.625rem"
    fontWeight: 600
    lineHeight: 1.1
  texto:
    fontFamily: "Atkinson Hyperlegible Next, system-ui, sans-serif"
    fontSize: "1.0625rem"
    fontWeight: 400
    lineHeight: 1.5
rounded:
  s: "4px"
  m: "8px"
  l: "12px"
spacing:
  e-1: "0.25rem"
  e-2: "0.5rem"
  e-3: "0.75rem"
  e-4: "1rem"
  e-5: "1.5rem"
  e-6: "2rem"
  e-7: "3rem"
  e-8: "4rem"
---

# Sistema de diseño: GemMype

La fuente normativa de los valores es `src/shared/styles/tokens.css`. Este documento explica cómo aplicarlos; la prueba `tokens.contraste.test.js` verifica el contraste AA de todos los pares declarados, en claro y oscuro. La página `/dev/muestra` (solo en desarrollo, no entra al build) enseña cada token y componente.

## Overview

**Idea visual: la cajonera.** En una ferretería, una botica o una bodega cada cajón lleva una etiqueta con una pestaña: nombre, rubro y cantidad, legibles a un metro de distancia. GemMype se rotula igual. Toda superficie que significa algo (stock bajo, fiado, ganancia, cada agente) lleva una **pestaña de cajón**: un rótulo con icono y nombre, unido al borde de la tarjeta, que usa el color del rol. El resto de la pantalla es papel cálido, tinta oscura y bordes firmes.

**Por qué sirve a este usuario.**
- El dueño mira el teléfono a pleno sol, de pie y entre clientes. Los fondos son papel claro con texto casi negro (contraste 15,6:1), los bordes de control superan 4:1 y los objetivos táctiles miden 44 px o más. No hay sombras, vidrio ni degradados: lo que no se lee al sol no se usa.
- Lee cifras en soles. Las cifras llevan fuente condensada y numerales tabulares, de modo que `S/ 1,284.50` y `S/ 312.00` alinean y se comparan de un vistazo.
- La pestaña repite el color con icono y palabra. Quien no distingue colores, o tiene la pantalla en brillo mínimo, igual lee «Stock bajo» o «Fiado».
- El jurado ve los cuatro agentes en un proyector. Cada agente tiene su tono, su icono y su nombre en una pestaña grande, y el tono se distingue de los demás en claro y oscuro (distancia OKLab mínima verificada por prueba).

**Identidad WhatsApp + Gemini, sin copiar la actual.** El verde es el del dueño (WhatsApp): un verde botella profundo en claro y un verde vivo en oscuro. El azul de Gemini existe solo como tono del orquestador y como anillo de foco. No hay degradado ni logotipo bicolor: la marca es un cuadrado verde con la chispa de cuatro puntas. La paleta anterior era un verde y un azul puros sobre neutros fríos con logotipo degradado; esta parte de papel cálido y cinco tonos de rol propios.

**Rechazos deliberados.** Degradado morado-azul, vidrio, tarjetas idénticas de icono más título más texto, el rótulo en mayúsculas sobre cada título, sombras, barra lateral de color en cajas redondeadas.

## Registro de decisiones

Las tomó quien implementó B2 sin consultar, porque el encargo lo pedía. El revisor puede cambiarlas.

1. **PRODUCT.md inferido del encargo**, sin entrevista (no había quién respondiera). Está en `frontend-next/PRODUCT.md` con los datos marcados como inferidos.
2. **Mundo visual.** Se escribieron siete candidatos del mundo del usuario, ordenados por resonancia: cartulina de precios fosforescente de bodega, billetes por denominación, rótulo pintado de fachada, cuaderno de fiados, boleta térmica, **cajonera con etiquetas de ferretería** y tejido kené. `concept-seed` asignó el sexto. No se relanzó: la cajonera cubre bodega, ferretería y botica (todas rotulan cajones y estantes) y soporta el color por rol.
3. **Retadores del sorteo, todos descartados**, con una disciplina tomada de cada uno:
   - Funda de disco con catálogo: descartado, sus bloques de color en lugar de palabras contradicen «el color nunca es la única señal». Se toma el compromiso total: una sola señal (la pestaña) codifica todo estado.
   - Catálogo de mascotas: descartado, es una rejilla de tarjetas iguales.
   - Marketing monocromo de software: descartado, es una página de venta. Se toma la disciplina del acento: el verde de marca solo aparece en el botón primario, el destino activo y los enlaces.
   - Billetera de pasajes aéreos: descartado, pero su idea de que «nada desaparece, se cancela» se adopta: `descartada` y `error` se muestran con icono y palabra, nunca se ocultan.
   - Léxico decimonónico: descartado, es un formato de lectura. Se toma el color en cuarentena: el tono vive en pestañas, insignias, iconos y bordes, nunca en rellenos grandes.
   - Registro de exposición de cuarto oscuro: descartado, es disfraz de herramienta. Se toma el conflicto sin color: toda diferencia de estado tiene forma (icono) además de tono.
4. **Sin comps ni página de decisión.** Modo Operate: se construye en código. El encargo prohibió despachar subagentes y preguntar al usuario.
5. **Selector de tema de dos estados** (sol o luna) en la cabecera, no tres. Sigue la guía de dark mode toggle: sin valor guardado manda el sistema; si el usuario elige lo opuesto al sistema se guarda, y si vuelve a elegir el mismo que el sistema se borra la preferencia.
6. **Tema sin scripts en línea.** `public/tema.js` es un script externo y bloqueante de 243 bytes que solo copia la preferencia guardada al `<meta name="color-scheme">`. Cumple la CSP futura (`script-src 'self'`) y evita el destello del tema equivocado.
7. **Navegación móvil.** Barra inferior con cuatro destinos y objetivos de 60 px de alto (zona del pulgar). En 1024 px o más pasa a riel lateral izquierdo.
8. **Iconos dibujados a mano** en `Icono.jsx`, un solo trazo de 2 px en rejilla de 24, sin librería ni emoji.

## Colors

Todos los colores son OKLCH dentro del gamut sRGB (la prueba lo exige). Se declaran con `light-dark()` y siguen al sistema; el selector manual cambia `color-scheme` del documento. Cada rol tiene dos tokens: `-tinta` (texto, icono y borde) y `-fondo` (relleno suave de la pestaña o insignia).

### Superficies y texto

| Token | Claro (L C H) | Oscuro (L C H) | Uso |
|---|---|---|---|
| `--fondo` | 0.965 0.008 95 | 0.19 0.012 165 | Página. Papel cálido en claro, verde casi negro en oscuro. |
| `--superficie` | 0.995 0.004 95 | 0.24 0.014 165 | Tarjetas, barra inferior, controles. |
| `--hundido` | 0.935 0.012 95 | 0.285 0.016 165 | Hover y fondo neutro. |
| `--linea` | 0.87 0.012 95 | 0.34 0.016 165 | Divisores decorativos. |
| `--borde` | 0.58 0.025 100 | 0.62 0.025 160 | Borde de controles: 4,2:1 y 4,6:1 sobre superficie. |
| `--texto` | 0.22 0.02 160 | 0.95 0.01 95 | Texto principal: 15,6:1 y 15,9:1 sobre fondo. |
| `--texto-suave` | 0.44 0.025 150 | 0.78 0.02 160 | Secundario: 6,9:1 y 9,3:1. Nunca más claro. |

### Marca

| Token | Claro | Oscuro | Uso |
|---|---|---|---|
| `--marca` | 0.45 0.095 165 | 0.8 0.17 158 | Botón primario, destino activo, enlaces, marca. |
| `--marca-sobre` | 0.99 0.005 95 | 0.2 0.04 165 | Texto sobre `--marca`: 6,9:1 y 10,3:1. |
| `--marca-fondo` | 0.93 0.04 165 | 0.3 0.06 160 | Pastilla del destino activo, selección. |
| `--foco` | 0.5 0.17 262 | 0.8 0.1 262 | Anillo de foco de 3 px: 6,1:1 y 8,7:1. |

### Roles semánticos

| Rol | Significa | Icono | Tinta sobre su fondo (claro / oscuro) | Tinta sobre superficie (claro / oscuro) |
|---|---|---|---|---|
| `stock` | Stock bajo; también error y descartada | caja con flecha abajo | 6,7 / 6,7 | 8,0 / 8,4 |
| `fiado` | Dinero por cobrar | libreta | 7,2 / 7,8 | 8,4 / 10,0 |
| `ganancia` | Ganancia; también listo y aceptada | flecha ascendente | 6,5 / 7,8 | 7,6 / 9,9 |
| `percepcion` | Agente de percepción | ojo | 6,7 / 7,7 | 7,7 / 9,7 |
| `orquestador` | Agente orquestador (Gemini) | chispa de cuatro puntas | 6,8 / 6,4 | 8,0 / 8,1 |
| `validador` | Agente validador | escudo con marca | 7,1 / 7,2 | 8,4 / 8,9 |
| `persistencia` | Agente de persistencia | archivo | 7,3 / 7,2 | 8,6 / 9,2 |

Tonos de agente: cian (205), azul Gemini (268), cantuta magenta (350) y ocre kraft (55). Tonos de dinero: rojo ají (30), mostaza (85) y verde (155). Los agentes y el dinero no comparten pantalla de forma habitual; aun así, todo rol lleva icono y nombre.

Estados de ejecución (contrato de eventos): `ok` usa el tono ganancia, `error` el tono stock, y `en_curso`, `omitido` y `propuesta` el neutro; `aceptada` y `descartada` heredan de ganancia y stock. Cada estado trae su propio icono y palabra (`roles.js`).

### Reglas con nombre

- **Regla de la pestaña.** Un rol se anuncia con icono, nombre y tono juntos. Ninguno de los tres va solo.
- **Regla del verde escaso.** `--marca` marca la acción y el lugar actual. Nunca colorea cifras ni rellena secciones.
- **Regla del color en cuarentena.** Los tonos de rol viven en pestañas, insignias, iconos y bordes; los rellenos son los `-fondo` suaves y solo en superficies pequeñas.

## Typography

Dos familias, ambas autohospedadas en `public/fonts/`, WOFF2 con subconjunto latino (incluye tildes, ñ, ¿, ¡, «», S/ y el signo menos). Sin latin-ext: el español del Perú no lo necesita.

| Rol | Familia | Archivo | Peso |
|---|---|---|---|
| Texto, controles y datos | Atkinson Hyperlegible Next, variable | 34 KB | 200 a 800 |
| Rótulos, títulos y cifras grandes | Barlow Condensed | 15 KB | 600 |

- Atkinson se diseñó para baja visión: distingue `0` de `O` (cero con barra) y `1` de `l`, útil en importes. Tiene `tnum`.
- Barlow Condensed rotula como una etiqueta de cajón y deja espacio a cifras largas en 375 px. Se usa desde 20 px: títulos, nombre de marca y cifras de `Stat`.
- `font-display: swap` en ambas. **Solo se precarga Atkinson** (la que pinta el texto inicial); Barlow se descarga al primer uso y entra por swap. `font-size-adjust: from-font` mantiene estable la altura de x entre el sustituto y la fuente real.
- Cifras: `font-variant-numeric: tabular-nums lining-nums` en importes y `Stat`. El símbolo `S/` va a 0,6 em en tono suave, separado de las cifras.

### Escala

`--t-xs` 0,8125 rem, `--t-sm` 0,9375, `--t-base` 1,0625 (17 px, el texto del teléfono), `--t-lg` 1,25, `--t-xl` 1,625, `--t-2xl` 2,25, `--t-3xl` 3. Interlínea 1,5 en texto y 1,1 en rótulos. Medida máxima 68ch. Títulos con `text-wrap: balance`.

## Layout

Mobile-first. Los breakpoints son tokens (`--bp-sm` 36 rem, `--bp-md` 48, `--bp-lg` 64, `--bp-xl` 80). Como las media queries no aceptan variables, se escriben en rem y una prueba verifica que cada `min-width` coincida con un breakpoint declarado.

- **Menos de 64 rem.** Cabecera superior (marca, estado de carga y selector de tema) y **barra de navegación inferior** pegada abajo con cuatro destinos. Icono de 22 px sobre rótulo de 13 px, 60 px de alto, `env(safe-area-inset-bottom)` respetado. El destino activo lleva pastilla `--marca-fondo`, peso 700 y `aria-current="page"`: no depende solo del color.
- **64 rem o más.** La barra pasa a riel lateral de 14 rem con icono y texto en fila, fijo bajo la cabecera. El contenido ocupa el resto.
- Espaciado: escala de 4 px (`--e-1` a `--e-8`). Más aire sobre un título que debajo. Sin rejillas de tarjetas iguales: el contenido manda la estructura.

## Elevation & Depth

Plana. No hay sombras: bajo sol directo se vuelven barro y en una pantalla barata cuestan pintado. La profundidad la dan el borde de 1,5 px, el cambio de superficie (`--fondo`, `--superficie`, `--hundido`) y la pestaña de cajón. En modo de colores forzados los bordes pasan a colores del sistema.

## Shapes

Radios de etiqueta, no de pastilla: `--r-s` 4 px (pestañas, insignias), `--r-m` 8 px (controles, tarjetas), `--r-l` 12 px (reservado). La tarjeta con rol pierde la esquina superior izquierda para unirse a su pestaña. Nada llega a 999 px.

## Motion

- Duraciones `--dur-1` 100 ms, `--dur-2` 180 ms, `--dur-3` 300 ms. Curva de salida exponencial `--ease-salida` (`cubic-bezier(0.16, 1, 0.3, 1)`); entrada `--ease-entrada`.
- Solo `transform` y `opacity` se animan; los cambios de color de fondo son transiciones cortas de estado.
- `prefers-reduced-motion: reduce` pone las tres duraciones en 0,01 ms y apaga el latido de la pantalla de carga. Una prueba exige que toda duración declarada quede anulada.
- Un solo movimiento propio: el latido de opacidad de la marca mientras carga. Lo demás es respuesta inmediata al toque (`scale(0.98)`).

## Components

Todos en `src/shared/ui/`, con CSS Modules y sin dependencias.

- **Button** (`primario`, `secundario`, `fantasma`). 44 px de alto mínimo. `ocupado` lo deshabilita y marca `aria-busy`. Admite `as` para enlaces.
- **Card.** Contenedor con borde. Con `rol`, muestra la pestaña de cajón (icono más nombre) y colorea el borde con la tinta del rol.
- **Tabs.** Patrón WAI-ARIA completo: lista, tab y panel, tabulación en el activo y flechas, Inicio y Fin para moverse. Activo con subrayado de 3 px y peso 700.
- **Badge.** Para un rol o un estado de ejecución: icono, palabra y tono. Sin `rol` ni `estado` es una insignia neutra de texto.
- **Stat.** Etiqueta con icono del rol, cifra grande condensada y nota. Se compone con `Importe` para soles.
- **Importe.** `S/` más cifras con `Intl.NumberFormat('es-PE')`. El signo negativo se muestra con «−» y se anuncia «negativo».
- **Empty.** Icono, título y acción; también compone la pantalla de error y la 404.
- **SelectorTema.** Botón de 44 px, sol o luna según el esquema vigente; su etiqueta nombra la acción.

## Do's and Don'ts

### Do

- Anunciar cada rol con pestaña: icono, nombre y tono juntos.
- Escribir los importes con `Importe`: `S/`, cifras tabulares, dos decimales.
- Medir contraste en ambos modos cuando se agrega un par de color: añadirlo a `tokens.contraste.test.js`.
- Mantener los objetivos táctiles en 44 px o más y la navegación a mano del pulgar.

### Don't

- No usar el color como única señal de un estado.
- No usar degradados, vidrio, sombras ni barras laterales de color.
- No poner un rótulo pequeño en mayúsculas sobre un título.
- No agregar scripts en línea ni estilos en línea que dependan de tema.
- No importar fuentes de terceros ni precargar más de una.
- No animar propiedades de layout.

## Presupuesto y verificación

JS inicial: 103,0 KB gzip (antes 100,9 KB; +2,1 KB por layout, iconos y selector de tema). CSS: 3,0 KB gzip. Fuentes: 49 KB en total, una precargada. `bun run lint`, `bun run test` y `bun run build` pasan; las capturas están en `B2-capturas/`.

## Pendientes

- Nombre y logotipo definitivos: la marca actual es un cuadrado verde con la chispa y el nombre en Barlow Condensed.
- B5 decidirá la composición del flujo de agentes; aquí solo se fijan tono, icono y pestaña por agente.
- `Cargando` (pantalla de arranque) no tiene captura: aparece por milisegundos.
