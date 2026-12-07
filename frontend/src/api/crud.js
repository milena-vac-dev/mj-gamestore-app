import { request } from './client'

// Las 4 operaciones CRUD de una entidad (ver src/entities.js)
export function crudApi({ endpoint }) {
  return {
    list: () => request(endpoint),
    create: (data) => request(endpoint, { method: 'POST', body: data }),
    update: (id, data) => request(`${endpoint}/${id}`, { method: 'PUT', body: data }),
    remove: (id) => request(`${endpoint}/${id}`, { method: 'DELETE' }),
  }
}