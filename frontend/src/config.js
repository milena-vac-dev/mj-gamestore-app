// Configuración general. Estos valores se cambian en el archivo frontend/.env
//   VITE_USE_MOCK=false   -> usa el backend real en lugar de los datos de ejemplo
//   VITE_API_URL=http://localhost:8000
export const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000'
export const USE_MOCK = import.meta.env.VITE_USE_MOCK !== 'false'