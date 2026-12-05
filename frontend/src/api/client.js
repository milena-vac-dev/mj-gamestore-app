import { API_URL } from '../config'

// Único lugar donde se hace fetch al backend.
export async function request(path, options = {}) {
  const res = await fetch(`${API_URL}${path}`, {
    headers: { 'Content-Type': 'application/json' },
    ...options,
    body: options.body ? JSON.stringify(options.body) : undefined,
  })

  if (!res.ok) {
    let message = ''
    try {
      const data = await res.json()
      message = data.detail || data.message || data.error || ''
    } catch {
      // la respuesta no era JSON
    }
    throw new Error(message || `Error ${res.status}`)
  }

  return res.status === 204 ? null : res.json()
}