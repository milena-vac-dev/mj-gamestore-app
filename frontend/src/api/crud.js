import { USE_MOCK } from '../config'
import { request } from './client'
import { mockData } from '../data/mockData'

// Devuelve las 4 operaciones CRUD de una entidad (ver src/entities.js).
//   Con USE_MOCK=true trabaja en memoria con los datos de ejemplo.
//   Con USE_MOCK=false llama al backend:
//     GET    {endpoint}        -> lista
//     POST   {endpoint}        -> crea
//     PUT    {endpoint}/{id}   -> actualiza
//     DELETE {endpoint}/{id}   -> elimina

const memory = {}
const table = (key) => (memory[key] ??= structuredClone(mockData[key] || []))
const wait = (value) => new Promise((resolve) => setTimeout(() => resolve(value), 150))

export function crudApi(entity) {
  const { key, endpoint, idField } = entity

  if (!USE_MOCK) {
    return {
      list: () => request(endpoint),
      create: (data) => request(endpoint, { method: 'POST', body: data }),
      update: (id, data) => request(`${endpoint}/${id}`, { method: 'PUT', body: data }),
      remove: (id) => request(`${endpoint}/${id}`, { method: 'DELETE' }),
    }
  }

  return {
    list: () => wait([...table(key)]),
    create: (data) => {
      const rows = table(key)
      const id = rows.reduce((max, r) => Math.max(max, Number(r[idField]) || 0), 0) + 1
      rows.push({ [idField]: id, ...data })
      return wait({ [idField]: id, ...data })
    },
    update: (id, data) => {
      const rows = table(key)
      const i = rows.findIndex((r) => String(r[idField]) === String(id))
      if (i >= 0) rows[i] = { ...rows[i], ...data }
      return wait(rows[i])
    },
    remove: (id) => {
      memory[key] = table(key).filter((r) => String(r[idField]) !== String(id))
      return wait(null)
    },
  }
}