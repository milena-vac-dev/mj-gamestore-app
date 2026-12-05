// AQUÍ se define cada tabla de la base de datos.
// Si la base de datos cambia (otro nombre de columna, un campo nuevo, etc.)
// solo hay que editar esta lista: la tabla y el formulario se arman solos.
//
//  key        nombre en la URL (/admin/games) y en los datos de ejemplo
//  endpoint   ruta del backend (cuando VITE_USE_MOCK=false)
//  idField    columna que identifica cada registro
//  titleField columna que se muestra al confirmar un borrado
//  columns    columnas de la tabla. format: 'money' | 'status' (opcional)
//  fields     campos del formulario. type: text | email | number | date | select | textarea
//             reglas opcionales: required, min, max, maxLength, options

const genreOptions = ['RPG', 'Acción', 'Aventura', 'Estrategia', 'Simulación', 'Carreras', 'Terror']

export const entities = {
  games: {
    key: 'games',
    label: 'Videojuegos',
    singular: 'videojuego',
    icon: 'gamepad',
    endpoint: '/api/games',
    idField: 'id',
    titleField: 'title',
    columns: [
      { name: 'id', label: 'ID' },
      { name: 'title', label: 'Título' },
      { name: 'genre', label: 'Género' },
      { name: 'price', label: 'Precio', format: 'money' },
      { name: 'status', label: 'Estado', format: 'status' },
    ],
    fields: [
      { name: 'title', label: 'Título', type: 'text', required: true, maxLength: 100 },
      { name: 'genre', label: 'Género', type: 'select', required: true, options: genreOptions },
      { name: 'price', label: 'Precio (USD)', type: 'number', required: true, min: 0.01, step: '0.01' },
      { name: 'release_date', label: 'Fecha de lanzamiento', type: 'date', required: true },
      { name: 'status', label: 'Estado', type: 'select', required: true, options: ['Activo', 'Agotado'] },
      { name: 'description', label: 'Descripción', type: 'textarea', maxLength: 300 },
    ],
  },

  users: {
    key: 'users',
    label: 'Usuarios',
    singular: 'usuario',
    icon: 'users',
    endpoint: '/api/users',
    idField: 'id',
    titleField: 'name',
    columns: [
      { name: 'id', label: 'ID' },
      { name: 'name', label: 'Nombre' },
      { name: 'email', label: 'Correo' },
      { name: 'country', label: 'País' },
      { name: 'created_at', label: 'Registro' },
    ],
    fields: [
      { name: 'name', label: 'Nombre', type: 'text', required: true, maxLength: 80 },
      { name: 'email', label: 'Correo', type: 'email', required: true, maxLength: 120 },
      { name: 'country', label: 'País', type: 'text', maxLength: 60 },
      { name: 'created_at', label: 'Fecha de registro', type: 'date', required: true },
    ],
  },

  purchases: {
    key: 'purchases',
    label: 'Compras',
    singular: 'compra',
    icon: 'cart',
    endpoint: '/api/purchases',
    idField: 'id',
    titleField: 'id',
    columns: [
      { name: 'id', label: 'ID' },
      { name: 'user_id', label: 'Usuario' },
      { name: 'game_id', label: 'Juego' },
      { name: 'price', label: 'Precio', format: 'money' },
      { name: 'date', label: 'Fecha' },
    ],
    fields: [
      { name: 'user_id', label: 'ID de usuario', type: 'number', required: true, min: 1, step: '1' },
      { name: 'game_id', label: 'ID de videojuego', type: 'number', required: true, min: 1, step: '1' },
      { name: 'price', label: 'Precio (USD)', type: 'number', required: true, min: 0.01, step: '0.01' },
      { name: 'date', label: 'Fecha', type: 'date', required: true },
    ],
  },

  genres: {
    key: 'genres',
    label: 'Géneros',
    singular: 'género',
    icon: 'tag',
    endpoint: '/api/genres',
    idField: 'id',
    titleField: 'name',
    columns: [
      { name: 'id', label: 'ID' },
      { name: 'name', label: 'Nombre' },
    ],
    fields: [{ name: 'name', label: 'Nombre', type: 'text', required: true, maxLength: 50 }],
  },
}