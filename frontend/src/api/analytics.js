import { request } from './client'

// Forma esperada: { reasons: ['texto'], items: [{ id, title, genre, price, match }] }
export const getRecommendations = () => request('/api/recommendations')

// Dashboard: un objeto vacío {} muestra los paneles vacíos.
export const getDashboard = (filters = {}) => {
  const query = new URLSearchParams(filters).toString()
  return request(`/api/dashboard?${query}`)
}