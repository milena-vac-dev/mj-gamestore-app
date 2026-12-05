export const money = (v) => (v === null || v === undefined || v === '' ? '—' : `$${Number(v).toFixed(2)}`)

export const show = (v) => (v === null || v === undefined || v === '' ? '—' : v)

// Color de portada de cada juego (se repite cada 4)
export const coverClass = (id) => `cover cover-${Math.abs(Number(id) || 0) % 4}`