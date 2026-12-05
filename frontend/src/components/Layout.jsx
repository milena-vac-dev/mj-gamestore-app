import { Link, NavLink, Outlet, useSearchParams } from 'react-router-dom'
import Icon from './Icon'
import { adminNav } from '../navigation'

// Estructura común: barra superior (con buscador) + menú lateral con iconos.
// area="store" para la tienda, area="admin" para el panel.
export default function Layout({ area }) {
  const [params, setParams] = useSearchParams()
  const isAdmin = area === 'admin'

  const onSearch = (e) => {
    const q = e.target.value
    setParams(q ? { q } : {}, { replace: true })
  }

  return (
    <div className="app">
      <header className="app-header">
        <Link to="/" className="brand">
          <Icon name="gamepad" size={28} />
          MJ GameStore
        </Link>
        <span className="badge badge-neutral">Administrador</span>
        <input
          type="search"
          className="search"
          aria-label="Buscar"
          placeholder={isAdmin ? 'Buscar en la tabla...' : 'Buscar videojuegos o géneros...'}
          value={params.get('q') || ''}
          onChange={onSearch}
        />
      </header>

      <div className="shell">
        <nav className="sidebar" aria-label="Menú principal">
          {adminNav.map((item) =>
            item.section ? (
              <span key={item.section} className="nav-section">
                {item.section}
              </span>
            ) : (
              <NavLink
                key={item.to}
                to={item.to}
                end
                className={({ isActive }) => 'nav-link' + (isActive ? ' active' : '')}
              >
                <Icon name={item.icon} />
                {item.label}
              </NavLink>
            ),
          )}
        </nav>
        <main className="content">
          <Outlet />
        </main>
      </div>
    </div>
  )
}