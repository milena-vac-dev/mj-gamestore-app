import { request } from './client'

// Tienda: recomendaciones activas
export const getRecommendations = () => request('/api/recommendations')

// Modelo 1 (Apriori): obtener reglas y métricas, o re-entrenar en vivo
export const getApriori = () => request('/api/ml/apriori')
export const retrainApriori = () => request('/api/ml/apriori/reentrenar', { method: 'POST' })

// Modelo 2 (K-Means - Compañero): descomentar cuando cree su endpoint
// export const getKMeans = () => request('/api/ml/kmeans')