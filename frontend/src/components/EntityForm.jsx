import { useState } from 'react'
import { validate, toPayload } from '../validation'

// Formulario genérico: los campos vienen de entities.js.
// onSave(payload) debe devolver una promesa; si falla, se muestra el mensaje del servidor.
export default function EntityForm({ title, fields, initial, onSave, onCancel }) {
    const [values, setValues] = useState(() =>
    Object.fromEntries(
      fields.map((f) => {
        const v = initial?.[f.name] ?? ''
        // Las fechas de la BD pueden traer hora (2025-03-14T00:00:00); el campo solo acepta AAAA-MM-DD
        return [f.name, f.type === 'date' ? String(v).slice(0, 10) : v]
      }),
    ),
  )
  const [errors, setErrors] = useState({})
  const [serverError, setServerError] = useState('')
  const [saving, setSaving] = useState(false)

  const change = (name, value) => setValues((v) => ({ ...v, [name]: value }))

  const submit = async (e) => {
    e.preventDefault()
    const found = validate(fields, values)
    setErrors(found)
    setServerError('')
    if (Object.keys(found).length > 0) return

    setSaving(true)
    try {
      await onSave(toPayload(fields, values))
    } catch (err) {
      setServerError(err.message)
      setSaving(false)
    }
  }

  return (
    <form className="form" onSubmit={submit} noValidate>
      <h2>{title}</h2>

      {fields.map((f) => {
        const id = `f-${f.name}`
        const error = errors[f.name]
        const common = {
          id,
          value: values[f.name],
          onChange: (e) => change(f.name, e.target.value),
          'aria-invalid': error ? 'true' : undefined,
          'aria-describedby': error ? `${id}-error` : undefined,
        }

        return (
          <div className="form-field" key={f.name}>
            <label htmlFor={id}>
              {f.label}
              {f.required && ' *'}
            </label>

            {f.type === 'select' && (
              <select {...common}>
                <option value="">Selecciona...</option>
                {f.options.map((o) => (
                  <option key={o} value={o}>
                    {o}
                  </option>
                ))}
              </select>
            )}
            {f.type === 'textarea' && <textarea rows="3" {...common} />}
            {f.type !== 'select' && f.type !== 'textarea' && (
              <input type={f.type} step={f.step} {...common} />
            )}

            {error && (
              <span id={`${id}-error`} className="field-error">
                {error}
              </span>
            )}
          </div>
        )
      })}

      <p className="hint">* Campos obligatorios.</p>
      {serverError && (
        <p className="field-error" role="alert">
          {serverError}
        </p>
      )}

      <div className="form-actions">
        <button type="submit" className="btn btn-primary" disabled={saving}>
          {saving ? 'Guardando...' : 'Guardar'}
        </button>
        <button type="button" className="btn" onClick={onCancel}>
          Cancelar
        </button>
      </div>
    </form>
  )
}