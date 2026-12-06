import { useEffect, useState } from 'react'
import { validate, toPayload } from '../validation'

const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000'

export default function EntityForm({ title, fields, initial, onSave, onCancel }) {
  const [values, setValues] = useState(() =>
    Object.fromEntries(
      fields.map((f) => {
        const v = initial?.[f.name] ?? ''
        return [f.name, f.type === 'date' ? String(v).slice(0, 10) : v]
      }),
    ),
  )
  const [errors, setErrors] = useState({})
  const [serverError, setServerError] = useState('')
  const [saving, setSaving] = useState(false)
  const [dynamicOptions, setDynamicOptions] = useState({})
  const [openDropdown, setOpenDropdown] = useState(null)

  useEffect(() => {
    let active = true
    fields.forEach(async (f) => {
      if (f.type === 'autocomplete' && f.optionsEndpoint) {
        try {
          const res = await fetch(`${API_BASE}${f.optionsEndpoint}`)
          if (!res.ok) return
          const data = await res.json()
          const formatted = data.map((item) =>
            item.name
              ? `${item.id} - ${item.name} (${item.email})`
              : `${item.id} - ${item.title} ($${item.price})`,
          )
          if (active) {
            setDynamicOptions((prev) => ({ ...prev, [f.name]: formatted }))
          }
        } catch {
          // Si falla la carga, permite escribir manualmente
        }
      }
    })
    return () => {
      active = false
    }
  }, [fields])

  const change = (name, value) => {
    setValues((v) => {
      const next = { ...v, [name]: value }
      if (name === 'game_id') {
        const match = String(value).match(/\(\$(\d+(?:\.\d+)?)\)/)
        if (match) next.price = match[1]
      }
      return next
    })
  }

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
          onChange: (e) => {
            let val = e.target.value
            if (f.type === 'number' && val !== '') {
              const num = Number(val)
              if (f.min !== undefined && num < f.min) return
              if (f.max !== undefined && num > f.max) return
            }
            change(f.name, val)
          },
          'aria-invalid': error ? 'true' : undefined,
          'aria-describedby': error ? `${id}-error` : undefined,
        }

        const query = String(values[f.name] || '').toLowerCase().trim()
        const filteredOptions =
          f.type === 'autocomplete'
            ? (dynamicOptions[f.name] || []).filter((opt) =>
                opt.toLowerCase().includes(query),
              )
            : []

        return (
          <div className="form-field" key={f.name} style={{ position: 'relative' }}>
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

            {f.type === 'autocomplete' && (
              <>
                <input
                  type="text"
                  autoComplete="off"
                  placeholder="Escribe para buscar..."
                  id={id}
                  value={values[f.name]}
                  onFocus={() => setOpenDropdown(f.name)}
                  onBlur={() => setTimeout(() => setOpenDropdown(null), 150)}
                  onChange={(e) => {
                    change(f.name, e.target.value)
                    setOpenDropdown(f.name)
                  }}
                />
                {openDropdown === f.name && filteredOptions.length > 0 && (
                  <ul
                    style={{
                      position: 'absolute',
                      top: '100%',
                      left: 0,
                      right: 0,
                      zIndex: 50,
                      marginTop: '4px',
                      maxHeight: '175px',
                      overflowY: 'auto',
                      backgroundColor: '#231f34',
                      border: '1px solid #4c4566',
                      borderRadius: '8px',
                      padding: '4px 0',
                      listStyle: 'none',
                      boxShadow: '0 8px 20px rgba(0, 0, 0, 0.45)',
                    }}
                  >
                    {filteredOptions.map((opt) => (
                      <li
                        key={opt}
                        onMouseDown={() => {
                          change(f.name, opt)
                          setOpenDropdown(null)
                        }}
                        style={{
                          padding: '8px 12px',
                          fontSize: '0.88rem',
                          color: '#f1f0f5',
                          cursor: 'pointer',
                          whiteSpace: 'nowrap',
                          overflow: 'hidden',
                          textOverflow: 'ellipsis',
                        }}
                        onMouseEnter={(e) => {
                          e.currentTarget.style.backgroundColor = '#7c3aed'
                        }}
                        onMouseLeave={(e) => {
                          e.currentTarget.style.backgroundColor = 'transparent'
                        }}
                      >
                        {opt}
                      </li>
                    ))}
                  </ul>
                )}
              </>
            )}

            {f.type !== 'select' && f.type !== 'textarea' && f.type !== 'autocomplete' && (
              <input
                type={f.type}
                step={f.step}
                min={f.min}
                max={f.max}
                readOnly={f.readOnly}
                onKeyDown={(e) => {
                  if (f.type === 'number' && f.min >= 0 && (e.key === '-' || e.key === 'e' || e.key === 'E')) {
                    e.preventDefault()
                  }
                }}
                style={f.readOnly ? { opacity: 0.7, cursor: 'not-allowed' } : undefined}
                {...common}
              />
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