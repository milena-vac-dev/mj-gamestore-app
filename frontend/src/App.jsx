import { Navigate, Route, Routes, useParams } from 'react-router-dom'
import Layout from './components/Layout'
import Store from './pages/Store'
import Dashboard from './pages/Dashboard'
import CrudPage from './pages/CrudPage'
import { entities } from './entities'

// /admin/games, /admin/users, ... usan la misma pantalla CRUD
function CrudRoute() {
  const { entity } = useParams()
  const config = entities[entity]
  if (!config) return <p className="hint">Esa sección no existe.</p>
  return <CrudPage key={entity} entity={config} />
}

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<Navigate to="/admin/dashboard" replace />} />

      <Route element={<Layout area="store" />}>
        <Route path="/tienda" element={<Store />} />
        <Route path="/para-ti" element={<Store view="foryou" />} />
      </Route>

      <Route path="/admin" element={<Layout area="admin" />}>
        <Route index element={<Navigate to="dashboard" replace />} />
        <Route path="dashboard" element={<Dashboard />} />
        <Route path=":entity" element={<CrudRoute />} />
      </Route>

      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}