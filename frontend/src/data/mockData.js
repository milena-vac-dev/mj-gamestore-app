// Datos de ejemplo. Se usan solo mientras VITE_USE_MOCK no sea "false".
export const mockData = {
  games: [
    { id: 1, title: 'Crown of Ash', genre: 'RPG', price: 24.99, release_date: '2025-02-10', status: 'Activo', description: 'RPG de mundo abierto con combate táctico.' },
    { id: 2, title: 'Ashen Vale', genre: 'RPG', price: 29.99, release_date: '2025-03-14', status: 'Activo', description: 'RPG de acción con exploración y combate rápido.' },
    { id: 3, title: 'Rune Keepers II', genre: 'RPG', price: 19.99, release_date: '2024-11-05', status: 'Activo', description: '' },
    { id: 4, title: 'Tidal Oath', genre: 'Aventura', price: 14.99, release_date: '2024-08-21', status: 'Agotado', description: '' },
    { id: 5, title: 'Neon Circuit', genre: 'Carreras', price: 12.99, release_date: '2025-01-30', status: 'Activo', description: '' },
    { id: 6, title: 'Hollow Spire', genre: 'Estrategia', price: 22.5, release_date: '2024-06-12', status: 'Agotado', description: '' },
  ],
  users: [
    { id: 1, name: 'Usuario Demo 1', email: 'demo1@correo.com', country: 'Ecuador', created_at: '2025-01-10' },
    { id: 2, name: 'Usuario Demo 2', email: 'demo2@correo.com', country: 'Perú', created_at: '2025-02-03' },
  ],
  purchases: [
    { id: 1, user_id: 1, game_id: 3, price: 19.99, date: '2025-03-01' },
    { id: 2, user_id: 2, game_id: 1, price: 24.99, date: '2025-03-04' },
  ],
  genres: [
    { id: 1, name: 'RPG' },
    { id: 2, name: 'Acción' },
    { id: 3, name: 'Aventura' },
    { id: 4, name: 'Estrategia' },
  ],
  recommendations: {
    reasons: ['Compraste un juego de RPG', 'Viste varias veces juegos de Aventura', 'Jugadores similares también compraron'],
    items: [
      { id: 1, title: 'Crown of Ash', genre: 'RPG / Aventura', price: 24.99, match: 94 },
      { id: 2, title: 'Ashen Vale', genre: 'RPG / Acción', price: 29.99, match: 91 },
      { id: 4, title: 'Tidal Oath', genre: 'Aventura', price: 14.99, match: 87 },
      { id: 6, title: 'Hollow Spire', genre: 'RPG táctico', price: 22.5, match: 84 },
    ],
  },
}