import { entities } from './entities'

const dashboard = { to: '/admin/dashboard', label: 'Dashboard', icon: 'chart' }

const shop = [
  { section: 'Tienda' },
  { to: '/tienda', label: 'Catálogo', icon: 'home' },
  { to: '/para-ti', label: 'Para ti', icon: 'star' },
]

// Menú lateral del panel de administración (las tablas salen de entities.js)
export const adminNav = [
{ section: 'Principal' },
  dashboard,
  ...shop,
  { section: 'Base de datos' },
  ...Object.values(entities).map((e) => ({ to: `/admin/${e.key}`, label: e.label, icon: e.icon })),
]