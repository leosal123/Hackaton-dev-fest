const numeroGemMype = '15556387125'
const numero = String(import.meta.env.VITE_WHATSAPP_NUMERO ?? numeroGemMype).replace(/\D/g, '')

export const enlaceRegistroWhatsApp = /^\d{8,15}$/.test(numero)
  ? `https://wa.me/${numero}?text=${encodeURIComponent('Hola')}`
  : null

export const numeroWhatsAppVisible = numero === numeroGemMype ? '+1 (555) 638-7125' : `+${numero}`
