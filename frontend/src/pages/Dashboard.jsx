import { useCallback, useEffect, useState } from 'react'
import { getDashboard } from '../api/analytics'
import { Panel, BarList } from '../components/Panel'
import PanelKMeans from '../components/PanelKMeans'
import { money, show } from '../utils'

// Indicadores. "key" es el nombre del dato dentro de data.kpis (ver src/api/analytics.js)
const KPIS = [
  { key: 'ventasTotales', label: 'Ventas totales', hint: 'USD en el periodo', money: true },
  { key: 'pedidos', label: 'Pedidos', hint: 'Compras completadas' },
  { key: 'usuariosActivos', label: 'Usuarios activos', hint: 'Con compra o visita' },
  { key: 'ticketPromedio', label: 'Ticket promedio', hint: 'USD por pedido', money: true },
]

// Gráficos de barras. "key" es el nombre del dato dentro de data
const BARS = [
  { key: 'ventasPorMes', title: 'Ventas por mes', emptyText: 'Sin datos. Aquí irá la evolución de ventas.', wide: true },
  { key: 'ventasPorGenero', title: 'Ventas por género', emptyText: 'Sin datos. Aquí irán las ventas por género.' },
  { key: 'topJuegos', title: 'Top videojuegos vendidos', emptyText: 'Sin datos. Aquí irá el ranking.' },
  { key: 'segmentos', title: 'Segmentos de usuarios (clustering)', emptyText: 'Sin datos. Aquí irán los grupos de jugadores.' },
]

const METRICS = [
  { key: 'precisionK', label: 'Precisión@K' },
  { key: 'cobertura', label: 'Cobertura del catálogo' },
  { key: 'clics', label: 'Clics en recomendados' },
  { key: 'compras', label: 'Compras desde recomendaciones' },
]

export default function Dashboard() {
  const [filters, setFilters] = useState({ periodo: '6m', genero: '', modelo: '' })
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const load = useCallback(async () => {
    setLoading(true)
    setError('')
    try {
      setData(await getDashboard(filters))
    } catch (e) {
      setError(e.message)
    } finally {
      setLoading(false)
    }
  }, [filters])

  useEffect(() => {
    load()
  }, [load])

  const set = (name) => (e) => setFilters((f) => ({ ...f, [name]: e.target.value }))
  const hasData = data && Object.keys(data).length > 0
  const kpis = data?.kpis || {}
  const metricas = data?.metricas || {}

  return (
    <>
      <div className="page-head">
        <div className="title-group">
          <h1>Dashboard analítico</h1>
          <span className="badge badge-neutral">{loading ? 'Cargando...' : hasData ? 'Datos cargados' : 'Sin datos cargados'}</span>
        </div>
        <button className="btn btn-primary" onClick={load}>Cargar datos</button>
      </div>

      {error && <p className="alert alert-error" role="alert">{error}</p>}

      <div className="filters">
        <div className="form-field">
          <label htmlFor="d-periodo">Periodo</label>
          <select id="d-periodo" value={filters.periodo} onChange={set('periodo')}>
            <option value="6m">Últimos 6 meses</option>
            <option value="1y">Último año</option>
            <option value="all">Todo el historial</option>
          </select>
        </div>
        <div className="form-field">
          <label htmlFor="d-genero">Género</label>
          <select id="d-genero" value={filters.genero} onChange={set('genero')}>
            <option value="">Todos</option>
            <option value="RPG">RPG</option>
            <option value="Acción">Acción</option>
            <option value="Aventura">Aventura</option>
          </select>
        </div>
        <div className="form-field">
          <label htmlFor="d-modelo">Modelo de recomendación</label>
          <select id="d-modelo" value={filters.modelo} onChange={set('modelo')}>
            <option value="">Todos los modelos</option>
            <option value="contenido">Basado en contenido</option>
            <option value="colaborativo">Filtrado colaborativo</option>
          </select>
        </div>
      </div>

      <div className="kpis">
        {KPIS.map((k) => (
          <div className="panel kpi" key={k.key}>
            <div className="hint">{k.label}</div>
            <strong>{k.money ? money(kpis[k.key]) : show(kpis[k.key])}</strong>
            <div className="hint">{k.hint}</div>
          </div>
        ))}
      </div>

      {/* Bloque K-Means: Segmentación de Usuarios (Agrupamiento No Supervisado) */}
      <PanelKMeans />

      <div className="dash-grid" style={{ marginTop: '16px' }}>
        {BARS.map((b) => (
          <Panel
            key={b.key}
            title={b.title}
            empty={!data?.[b.key]?.length}
            emptyText={b.emptyText}
            className={b.wide ? 'wide' : ''}
          >
            <BarList items={data?.[b.key] || []} />
          </Panel>
        ))}

        <Panel
          title="Juegos que se compran juntos (reglas de asociación)"
          empty={!data?.reglas?.length}
          emptyText="Sin datos. Aquí irán las reglas de asociación."
          className="wide"
        >
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Si compra</th>
                  <th>Entonces compra</th>
                  <th>Soporte</th>
                  <th>Confianza</th>
                  <th>Lift</th>
                </tr>
              </thead>
              <tbody>
                {(data?.reglas || []).map((r, i) => (
                  <tr key={i}>
                    <td>{r.antecedente}</td>
                    <td>{r.consecuente}</td>
                    <td>{show(r.soporte)}</td>
                    <td>{show(r.confianza)}</td>
                    <td>{show(r.lift)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Panel>
      </div>

      <section className="panel" aria-label="Desempeño del sistema de recomendación">
        <h2>Desempeño del sistema de recomendación</h2>
        <div className="kpis">
          {METRICS.map((m) => (
            <div className="metric" key={m.key}>
              <div className="hint">{m.label}</div>
              <strong>{show(metricas[m.key])}</strong>
            </div>
          ))}
        </div>
      </section>
    </>
  )
}