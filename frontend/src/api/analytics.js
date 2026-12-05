import { USE_MOCK } from '../config'
import { request } from './client'
import { mockData } from '../data/mockData'

const wait = (value) => new Promise((resolve) => setTimeout(() => resolve(value), 150))

// Recomendaciones para la tienda.
// Forma esperada: { reasons: ['texto', ...], items: [{ id, title, genre, price, match }] }
export const getRecommendations = () =>
  USE_MOCK ? wait(mockData.recommendations) : request('/api/recommendations')

// Datos del dashboard (resultados de los modelos de minería de datos).
// Devolver null (o un objeto vacío) muestra los paneles vacíos.
// Forma esperada:
// {
//   kpis:            { ventasTotales, pedidos, usuariosActivos, ticketPromedio },
//   ventasPorMes:    [{ label, value }],
//   ventasPorGenero: [{ label, value }],
//   topJuegos:       [{ label, value }],
//   segmentos:       [{ label, value }],
//   reglas:          [{ antecedente, consecuente, soporte, confianza, lift }],
//   metricas:        { precisionK, cobertura, clics, compras }
// }
export const getDashboard = (filters = {}) => {
  if (USE_MOCK) return wait(null)
  const query = new URLSearchParams(filters).toString()
  return request(`/api/dashboard?${query}`)
}