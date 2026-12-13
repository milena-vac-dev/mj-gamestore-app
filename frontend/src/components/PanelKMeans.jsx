import { useEffect, useState } from 'react'

const API_BASE = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000'

export default function PanelKMeans() {
  const [data, setData] = useState(null)
  const [selectedK, setSelectedK] = useState('')
  const [filtroSegmento, setFiltroSegmento] = useState('TODOS')
  const [hoverUser, setHoverUser] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const cargarModelo = async (kVal = '', reintentos = 3) => {
    setLoading(true)
    setError('')
    try {
      const url = kVal
        ? `${API_BASE}/api/ml/segmentacion-usuarios?k=${kVal}`
        : `${API_BASE}/api/ml/segmentacion-usuarios`
      const res = await fetch(url)
      if (!res.ok) {
        const errData = await res.json().catch(() => ({}))
        throw new Error(errData.detail || `Error HTTP ${res.status}`)
      }
      const json = await res.json()
      setData(json)
      setLoading(false)
    } catch (err) {
      if (reintentos > 0) {
        setTimeout(() => cargarModelo(kVal, reintentos - 1), 1500)
      } else {
        setError(err.message)
        setLoading(false)
      }
    }
  }

  useEffect(() => {
    cargarModelo()
  }, [])

  const handleCambioK = (nuevoK) => {
    setSelectedK(nuevoK)
    setFiltroSegmento('TODOS')
    cargarModelo(nuevoK)
  }

  if (loading && !data) {
    return (
      <div style={styles.card}>
        <p style={{ color: '#cbd5e1', margin: 0 }}>Entrenando modelo K-Means con datos de MySQL...</p>
      </div>
    )
  }

  if (error) {
    return (
      <div style={styles.card}>
        <p style={{ color: '#f87171', margin: 0 }}>Error en K-Means: {error}</p>
      </div>
    )
  }

  if (!data) return null

  const usuariosFiltrados =
    filtroSegmento === 'TODOS'
      ? data.usuarios
      : data.usuarios.filter((u) => String(u.cluster_id) === filtroSegmento)

  // Escalas para el gráfico de dispersión (Horas promedio vs Gasto total)
  const maxHoras = Math.max(...data.usuarios.map((u) => u.horas_promedio), 10)
  const maxGasto = Math.max(...data.usuarios.map((u) => u.gasto_total), 50)
  const chartW = 540
  const chartH = 250
  const pad = 38

  return (
    <section style={styles.wrapper}>
      {/* Cabecera del bloque K-Means */}
      <div style={styles.headerRow}>
        <div>
          <h3 style={styles.title}>Segmentación de Jugadores (K-Means)</h3>
          <p style={styles.subtitle}>
            Agrupamiento no supervisado basado en gasto acumulado, compras, horas jugadas y perfil demográfico.
          </p>
        </div>

        <div style={styles.controls}>
          <label style={styles.labelInline}>
            Número de clústeres (k):
            <select
              value={selectedK}
              onChange={(e) => handleCambioK(e.target.value)}
              style={styles.select}
            >
              <option value="">Automático (k = {data.k_optimo})</option>
              <option value="2">k = 2 grupos</option>
              <option value="3">k = 3 grupos</option>
              <option value="4">k = 4 grupos</option>
              <option value="5">k = 5 grupos</option>
            </select>
          </label>
          <button type="button" onClick={() => cargarModelo(selectedK)} style={styles.btnRefresh}>
            Recalcular
          </button>
        </div>
      </div>

      {/* KPIs de evaluación técnica (Rúbrica) */}
      <div style={styles.kpiGrid}>
        <div style={styles.kpiBox}>
          <span style={styles.kpiLabel}>Clústeres Activos (k)</span>
          <strong style={styles.kpiValue}>{data.k_optimo} segmentos</strong>
        </div>
        <div style={styles.kpiBox}>
          <span style={styles.kpiLabel}>Coeficiente de Silueta</span>
          <strong style={{ ...styles.kpiValue, color: '#a78bfa' }}>{data.coeficiente_silueta}</strong>
        </div>
        <div style={styles.kpiBox}>
          <span style={styles.kpiLabel}>Inercia (WCSS)</span>
          <strong style={styles.kpiValue}>{data.inercia}</strong>
        </div>
        <div style={styles.kpiBox}>
          <span style={styles.kpiLabel}>Usuarios Analizados</span>
          <strong style={styles.kpiValue}>{data.total_usuarios}</strong>
        </div>
      </div>

      {/* Tarjetas de perfiles de clúster */}
      <div style={styles.clusterGrid}>
        {data.clusters.map((c) => (
          <div
            key={c.cluster_id}
            style={{
              ...styles.clusterCard,
              borderLeft: `4px solid ${c.color}`,
            }}
          >
            <div style={styles.clusterTop}>
              <strong style={{ color: '#f8fafc', fontSize: '0.98rem' }}>{c.nombre}</strong>
              <span style={{ ...styles.badge, backgroundColor: c.color }}>
                {c.total_usuarios} ({c.porcentaje}%)
              </span>
            </div>
            <p style={styles.clusterDesc}>{c.descripcion}</p>
            <div style={styles.clusterMetrics}>
              <span>Gasto medio: <strong>${c.gasto_medio}</strong></span>
              <span>Compras: <strong>{c.compras_promedio}</strong></span>
              <span>Horas: <strong>{c.horas_promedio}h</strong></span>
            </div>
            <p style={styles.clusterAction}>Acción: {c.accion}</p>
          </div>
        ))}
      </div>

      {/* Gráficos: Dispersión + Método del Codo / Silueta */}
      <div style={styles.chartsGrid}>
        {/* Gráfico de Dispersión: Horas Promedio vs Gasto Total */}
        <div style={styles.card}>
          <h4 style={styles.cardTitle}>Dispersión: Horas Promedio vs. Gasto Total (USD)</h4>
          <svg viewBox={`0 0 ${chartW} ${chartH}`} style={{ width: '100%', height: 'auto' }}>
            {/* Ejes */}
            <line x1={pad} y1={chartH - pad} x2={chartW - 15} y2={chartH - pad} stroke="#475569" />
            <line x1={pad} y1={15} x2={pad} y2={chartH - pad} stroke="#475569" />

            {/* Etiquetas de ejes */}
            <text x={chartW / 2} y={chartH - 8} fill="#94a3b8" fontSize="11" textAnchor="middle">
              Horas promedio jugadas (h)
            </text>
            <text
              x={13}
              y={chartH / 2}
              fill="#94a3b8"
              fontSize="11"
              textAnchor="middle"
              transform={`rotate(-90, 13, ${chartH / 2})`}
            >
              Gasto total ($)
            </text>

            {/* Puntos de usuarios */}
            {data.usuarios.map((u) => {
              const cx = pad + (u.horas_promedio / maxHoras) * (chartW - pad - 25)
              const cy = chartH - pad - (u.gasto_total / maxGasto) * (chartH - pad - 25)
              return (
                <circle
                  key={u.id_usuario}
                  cx={cx}
                  cy={cy}
                  r={hoverUser?.id_usuario === u.id_usuario ? 7 : 5}
                  fill={u.color}
                  fillOpacity="0.85"
                  stroke="#0f172a"
                  strokeWidth="1"
                  style={{ cursor: 'pointer' }}
                  onMouseEnter={() => setHoverUser(u)}
                  onMouseLeave={() => setHoverUser(null)}
                />
              )
            })}
          </svg>

          <div style={{ minHeight: '22px', fontSize: '0.82rem', color: '#cbd5e1', marginTop: '4px' }}>
            {hoverUser ? (
              <span>
                <strong>{hoverUser.nombre_usuario}</strong> ({hoverUser.segmento}) —{' '}
                {hoverUser.horas_promedio}h jugadas | ${hoverUser.gasto_total} gastados ({hoverUser.num_compras} compras)
              </span>
            ) : (
              <span>Pasa el cursor sobre un punto para inspeccionar el usuario.</span>
            )}
          </div>
        </div>

        {/* Tabla/Barras de Evaluación Técnica k = 2..5 */}
        <div style={styles.card}>
          <h4 style={styles.cardTitle}>Validación Técnica (Método del Codo y Silueta)</h4>
          <p style={{ fontSize: '0.82rem', color: '#94a3b8', marginTop: 0 }}>
            Comparativa de cohesión por número de clústeres para justificar el <strong>k</strong> elegido:
          </p>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '10px', marginTop: '10px' }}>
            {data.evaluacion_k.map((ev) => {
              const activo = ev.k === data.k_optimo
              const anchoBarra = Math.max(8, Math.min(100, Math.round(ev.silueta * 180)))
              return (
                <div
                  key={ev.k}
                  style={{
                    padding: '8px 10px',
                    borderRadius: '8px',
                    backgroundColor: activo ? 'rgba(139, 92, 246, 0.18)' : 'rgba(15, 23, 42, 0.45)',
                    border: activo ? '1px solid #8b5cf6' : '1px solid #334155',
                  }}
                >
                  <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.84rem', marginBottom: '4px' }}>
                    <strong style={{ color: '#f8fafc' }}>
                      k = {ev.k} {activo ? '(Activo)' : ''}
                    </strong>
                    <span style={{ color: '#cbd5e1' }}>
                      Silueta: <strong>{ev.silueta}</strong> | Inercia: {ev.inercia}
                    </span>
                  </div>
                  <div style={{ width: '100%', height: '6px', backgroundColor: '#1e293b', borderRadius: '4px' }}>
                    <div
                      style={{
                        width: `${anchoBarra}%`,
                        height: '100%',
                        backgroundColor: activo ? '#8b5cf6' : '#64748b',
                        borderRadius: '4px',
                      }}
                    />
                  </div>
                </div>
              )
            })}
          </div>
        </div>
      </div>

      {/* Alertas Tempranas */}
      <div style={styles.card}>
        <h4 style={styles.cardTitle}>Alertas Tempranas y Decisiones Comerciales</h4>
        <div style={styles.alertsGrid}>
          {data.alertas.map((al, idx) => (
            <div key={idx} style={styles.alertBox}>
              <strong style={{ color: '#e2e8f0', display: 'block', marginBottom: '4px' }}>{al.titulo}</strong>
              <span style={{ color: '#cbd5e1', fontSize: '0.85rem' }}>{al.mensaje}</span>
            </div>
          ))}
        </div>
      </div>

      {/* Tabla filtrable de usuarios segmentados */}
      <div style={styles.card}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '10px', flexWrap: 'wrap', gap: '8px' }}>
          <h4 style={{ ...styles.cardTitle, margin: 0 }}>Usuarios Clasificados por Segmento</h4>
          <select
            value={filtroSegmento}
            onChange={(e) => setFiltroSegmento(e.target.value)}
            style={styles.select}
          >
            <option value="TODOS">Todos los segmentos ({data.usuarios.length})</option>
            {data.clusters.map((c) => (
              <option key={c.cluster_id} value={String(c.cluster_id)}>
                {c.nombre} ({c.total_usuarios})
              </option>
            ))}
          </select>
        </div>

        <div style={{ overflowX: 'auto', maxHeight: '260px' }}>
          <table style={styles.table}>
            <thead>
              <tr>
                <th style={styles.th}>ID</th>
                <th style={styles.th}>Usuario</th>
                <th style={styles.th}>País</th>
                <th style={styles.th}>Compras</th>
                <th style={styles.th}>Gasto Total</th>
                <th style={styles.th}>Horas Prom.</th>
                <th style={styles.th}>Segmento K-Means</th>
              </tr>
            </thead>
            <tbody>
              {usuariosFiltrados.map((u) => (
                <tr key={u.id_usuario}>
                  <td style={styles.td}>{u.id_usuario}</td>
                  <td style={styles.td}>{u.nombre_usuario}</td>
                  <td style={styles.td}>{u.pais}</td>
                  <td style={styles.td}>{u.num_compras}</td>
                  <td style={styles.td}>${u.gasto_total.toFixed(2)}</td>
                  <td style={styles.td}>{u.horas_promedio}h</td>
                  <td style={styles.td}>
                    <span style={{ ...styles.badge, backgroundColor: u.color }}>{u.segmento}</span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </section>
  )
}

const styles = {
  wrapper: {
    display: 'flex',
    flexDirection: 'column',
    gap: '16px',
    marginTop: '16px',
  },
  headerRow: {
    display: 'flex',
    justifyContent: 'space-between',
    alignItems: 'center',
    flexWrap: 'wrap',
    gap: '12px',
  },
  title: {
    margin: 0,
    fontSize: '1.2rem',
    color: '#f8fafc',
  },
  subtitle: {
    margin: '4px 0 0',
    fontSize: '0.86rem',
    color: '#94a3b8',
  },
  controls: {
    display: 'flex',
    alignItems: 'center',
    gap: '10px',
    flexWrap: 'wrap',
  },
  labelInline: {
    display: 'flex',
    alignItems: 'center',
    gap: '8px',
    fontSize: '0.85rem',
    color: '#cbd5e1',
  },
  select: {
    backgroundColor: '#1e1b2e',
    color: '#f8fafc',
    border: '1px solid #4c4566',
    borderRadius: '6px',
    padding: '6px 10px',
    fontSize: '0.85rem',
  },
  btnRefresh: {
    backgroundColor: '#7c3aed',
    color: '#fff',
    border: 'none',
    borderRadius: '6px',
    padding: '7px 12px',
    fontSize: '0.85rem',
    cursor: 'pointer',
  },
  kpiGrid: {
    display: 'grid',
    gridTemplateColumns: 'repeat(auto-fit, minmax(170px, 1fr))',
    gap: '12px',
  },
  kpiBox: {
    backgroundColor: '#1e1b2e',
    border: '1px solid #352f4d',
    borderRadius: '10px',
    padding: '12px 14px',
    display: 'flex',
    flexDirection: 'column',
    gap: '4px',
  },
  kpiLabel: {
    fontSize: '0.78rem',
    color: '#94a3b8',
  },
  kpiValue: {
    fontSize: '1.15rem',
    color: '#f8fafc',
  },
  clusterGrid: {
    display: 'grid',
    gridTemplateColumns: 'repeat(auto-fit, minmax(260px, 1fr))',
    gap: '12px',
  },
  clusterCard: {
    backgroundColor: '#1e1b2e',
    border: '1px solid #352f4d',
    borderRadius: '10px',
    padding: '14px',
    display: 'flex',
    flexDirection: 'column',
    gap: '8px',
  },
  clusterTop: {
    display: 'flex',
    justifyContent: 'space-between',
    alignItems: 'center',
    gap: '8px',
  },
  clusterDesc: {
    margin: 0,
    fontSize: '0.83rem',
    color: '#cbd5e1',
  },
  clusterMetrics: {
    display: 'flex',
    justifyContent: 'space-between',
    fontSize: '0.82rem',
    color: '#e2e8f0',
    backgroundColor: 'rgba(15, 23, 42, 0.5)',
    padding: '6px 8px',
    borderRadius: '6px',
  },
  clusterAction: {
    margin: 0,
    fontSize: '0.8rem',
    color: '#a78bfa',
  },
  chartsGrid: {
    display: 'grid',
    gridTemplateColumns: 'repeat(auto-fit, minmax(320px, 1fr))',
    gap: '14px',
  },
  card: {
    backgroundColor: '#1e1b2e',
    border: '1px solid #352f4d',
    borderRadius: '10px',
    padding: '14px',
  },
  cardTitle: {
    margin: '0 0 10px',
    fontSize: '0.96rem',
    color: '#f8fafc',
  },
  alertsGrid: {
    display: 'grid',
    gridTemplateColumns: 'repeat(auto-fit, minmax(250px, 1fr))',
    gap: '10px',
  },
  alertBox: {
    backgroundColor: 'rgba(124, 58, 237, 0.12)',
    border: '1px solid rgba(139, 92, 246, 0.35)',
    borderRadius: '8px',
    padding: '10px 12px',
  },
  badge: {
    color: '#fff',
    fontSize: '0.75rem',
    fontWeight: 600,
    padding: '2px 8px',
    borderRadius: '999px',
    whiteSpace: 'nowrap',
  },
  table: {
    width: '100%',
    borderCollapse: 'collapse',
    fontSize: '0.84rem',
  },
  th: {
    textAlign: 'left',
    padding: '8px',
    borderBottom: '1px solid #352f4d',
    color: '#94a3b8',
    position: 'sticky',
    top: 0,
    backgroundColor: '#1e1b2e',
  },
  td: {
    padding: '8px',
    borderBottom: '1px solid #2a243d',
    color: '#e2e8f0',
  },
}