// Validación del formulario (frontend). Usa las reglas definidas en entities.js.
// El backend debe validar de nuevo; si devuelve un error, el formulario lo muestra.
export function validate(fields, values) {
  const errors = {}

  for (const f of fields) {
    const raw = values[f.name]
    const v = typeof raw === 'string' ? raw.trim() : raw

    if (v === '' || v === null || v === undefined) {
      if (f.required) errors[f.name] = 'Este campo es obligatorio.'
      continue
    }

    if (f.type === 'number') {
      const n = Number(v)
      if (Number.isNaN(n)) errors[f.name] = 'Debe ser un número.'
      else if (f.min !== undefined && n < f.min) errors[f.name] = `Debe ser mayor o igual a ${f.min}.`
      else if (f.max !== undefined && n > f.max) errors[f.name] = `Debe ser menor o igual a ${f.max}.`
    } else if (f.type === 'email' && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(v)) {
      errors[f.name] = 'Escribe un correo válido.'
    } else if (f.maxLength && String(v).length > f.maxLength) {
      errors[f.name] = `Máximo ${f.maxLength} caracteres.`
    }
  }

  return errors
}

// Convierte los valores del formulario al objeto que se envía al backend.
export function toPayload(fields, values) {
  const out = {}
  for (const f of fields) {
    const raw = values[f.name]
    const v = typeof raw === 'string' ? raw.trim() : raw
    out[f.name] = v === '' || v === undefined ? null : f.type === 'number' ? Number(v) : v
  }
  return out
}