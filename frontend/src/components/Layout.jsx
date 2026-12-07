import { useEffect, useRef } from 'react'
import { Link, NavLink, Outlet, useSearchParams } from 'react-router-dom'
import Icon from './Icon'
import { adminNav } from '../navigation'

// Estructura común: encabezado (logo, búsqueda, administrador) + menú lateral con iconos.
// area="store" para la tienda, area="admin" para el panel.
export default function Layout({ area }) {
  const [params, setParams] = useSearchParams()
  const searchRef = useRef(null)
  const isAdmin = area === 'admin'
  const q = params.get('q') || ''

  const onSearch = (e) => {
    const value = e.target.value
    setParams(value ? { q: value } : {}, { replace: true })
  }

  // Atajos: "/" o Ctrl+K enfocan la búsqueda; Esc la limpia.
  useEffect(() => {
    const onKey = (e) => {
      const el = e.target
      const escribiendo = el.tagName === 'INPUT' || el.tagName === 'TEXTAREA' || el.tagName === 'SELECT' || el.isContentEditable
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault()
        searchRef.current?.focus()
        searchRef.current?.select()
      } else if (e.key === '/' && !escribiendo) {
        e.preventDefault()
        searchRef.current?.focus()
      }
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [])

  const onSearchKeyDown = (e) => {
    if (e.key === 'Escape') {
      setParams({}, { replace: true })
      e.currentTarget.blur()
    }
  }

  return (
    <div className="app">
      <header className="app-header">
        <Link to="/" className="brand">
          <Icon name="gamepad" size={26} />
          MJ GameStore
        </Link>

        <div className="header-bar">
          <div className="search-box">
            <input
              ref={searchRef}
              type="text"
              className="search"
              aria-label="Buscar"
              title="Atajos: / o Ctrl+K para buscar, Esc para limpiar"
              placeholder={isAdmin ? 'Buscar en la tabla...' : 'Buscar videojuegos o géneros...'}
              value={q}
              onChange={onSearch}
              onKeyDown={onSearchKeyDown}
            />
            {!q && <kbd>Ctrl K</kbd>}
          </div>

          <div className="user">
            <span className="avatar" aria-hidden="true">A</span>
            Administrador
          </div>
        </div>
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