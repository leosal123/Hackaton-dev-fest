const trazos = {
  ojo: (
    <>
      <path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12z" />
      <circle cx="12" cy="12" r="3" />
    </>
  ),
  chispa: <path d="M12 3c.6 5 3.4 8.4 9 9-5.6.6-8.4 4-9 9-.6-5-3.4-8.4-9-9 5.6-.6 8.4-4 9-9z" />,
  escudo: (
    <>
      <path d="M12 3l8 3v6c0 4.5-3.2 8-8 9-4.8-1-8-4.5-8-9V6z" />
      <path d="M8.5 12l2.5 2.5 4.5-5" />
    </>
  ),
  archivo: (
    <>
      <ellipse cx="12" cy="6" rx="8" ry="3" />
      <path d="M4 6v12c0 1.7 3.6 3 8 3s8-1.3 8-3V6" />
      <path d="M4 12c0 1.7 3.6 3 8 3s8-1.3 8-3" />
    </>
  ),
  stock: (
    <>
      <path d="M4 8l8-4 8 4v8l-8 4-8-4z" />
      <path d="M12 9v6M9.5 12.5L12 15l2.5-2.5" />
    </>
  ),
  fiado: (
    <>
      <path d="M6 3h12v18H6z" />
      <path d="M9 8h6M9 12h6M9 16h3" />
    </>
  ),
  ganancia: <path d="M3 17l6-6 4 4 8-8M15 7h6v6" />,
  ok: <path d="M5 12.5l4.5 4.5L19 7.5" />,
  error: <path d="M6 6l12 12M18 6L6 18" />,
  omitido: <path d="M6 12h12" />,
  curso: (
    <>
      <circle cx="12" cy="12" r="9" />
      <path d="M12 7v5l3 2" />
    </>
  ),
  propuesta: (
    <>
      <circle cx="12" cy="12" r="9" />
      <path d="M9.5 9.5a2.5 2.5 0 1 1 3.5 2.3c-.7.4-1 1-1 1.7M12 17v.01" />
    </>
  ),
  aviso: <path d="M12 3l10 18H2zM12 10v5M12 18v.01" />,
  panel: <path d="M4 4h7v7H4zM13 4h7v4h-7zM13 11h7v9h-7zM4 14h7v6H4z" />,
  tienda: <path d="M3 4h18l1 6H2zM4 10v10h16V10M9 20v-5h6v5" />,
  agentes: (
    <>
      <circle cx="12" cy="5" r="2.5" />
      <circle cx="5" cy="19" r="2.5" />
      <circle cx="19" cy="19" r="2.5" />
      <path d="M11 7.3L6 16.7M13 7.3l5 9.4M7.5 19h9" />
    </>
  ),
  simulador: <path d="M4 5h16v11H9l-5 4z" />,
  sol: (
    <>
      <circle cx="12" cy="12" r="4" />
      <path d="M12 2v3M12 19v3M2 12h3M19 12h3M4.9 4.9L7 7M17 17l2.1 2.1M4.9 19.1L7 17M17 7l2.1-2.1" />
    </>
  ),
  luna: <path d="M20 14.5A8.5 8.5 0 0 1 9.5 4 8.5 8.5 0 1 0 20 14.5z" />,
  flecha: <path d="M4 12h16M14 6l6 6-6 6" />,
  microfono: (
    <>
      <rect x="9" y="3" width="6" height="11" rx="3" />
      <path d="M5 11a7 7 0 0 0 14 0M12 18v3" />
    </>
  ),
  herramienta: <path d="M20 7.5a4.5 4.5 0 0 1-6 4.2l-7.5 7.5a1.8 1.8 0 0 1-2.7-2.5l7.5-7.5A4.5 4.5 0 0 1 16.5 3l-2.7 2.7.5 2.5 2.5.5z" />,
  cruz: <path d="M9 3h6v6h6v6h-6v6H9v-6H3V9h6z" />,
  camisa: <path d="M8.5 3L3 6l2 4.5 3-1V21h8V9.5l3 1L21 6l-5.5-3a3.5 3.5 0 0 1-7 0z" />,
  libro: (
    <>
      <path d="M5 4h11a3 3 0 0 1 3 3v13H8a3 3 0 0 1-3-3z" />
      <path d="M5 17a3 3 0 0 1 3-3h11" />
    </>
  ),
  camara: (
    <>
      <path d="M4 8h3l2-3h6l2 3h3v11H4z" />
      <circle cx="12" cy="13" r="3.5" />
    </>
  ),
  enviar: <path d="M3 11.5L21 3l-8.5 18-2-7.5z" />,
  copiar: (
    <>
      <rect x="8" y="8" width="12" height="12" rx="2" />
      <path d="M16 8V5a1 1 0 0 0-1-1H5a1 1 0 0 0-1 1v10a1 1 0 0 0 1 1h3" />
    </>
  ),
  olla: <path d="M4 11h16v5a4 4 0 0 1-4 4H8a4 4 0 0 1-4-4zM2.5 11h19M9 7c0-1.3 1-1.3 1-2.7M14 7c0-1.3 1-1.3 1-2.7" />,
}

export function Icono({ nombre, tamano = 20 }) {
  return (
    <svg
      width={tamano}
      height={tamano}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
      focusable="false"
    >
      {trazos[nombre]}
    </svg>
  )
}
