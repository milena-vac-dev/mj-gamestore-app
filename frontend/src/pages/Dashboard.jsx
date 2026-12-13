import { useCallback, useEffect, useRef, useState } from 'react'
import { getApriori, retrainApriori } from '../api/analytics'
import { Panel, BarList } from '../components/Panel'
import Chart from 'chart.js/auto'

export default function Dashboard() {
  const [apriori, setApriori] = useState(null)
  const [loading, setLoading] = useState(true)
  const [retraining, setRetraining] = useState(false)
  const [error, setError] = useState('')
  const [juegoFiltro, setJuegoFiltro] = useState('Todos')

  const chartRef = useRef(null)
  const chartInstance = useRef(null)

  const cargarDatos = useCallback(async () => {
    setLoading(true)
    setError('')
    try {
      const data = await getApriori()
      setApriori(data)
    } catch (e) {
      setError(e.message)
    } finally {
      setLoading(false)
    }
  }, [])

  const handleReentrenar = async () => {
    setRetraining(true)
    setError('')
    try {
      const data = await retrainApriori()
      setApriori(data)
      setJuegoFiltro('Todos')
    } catch (e) {
      setError(e.message)
    } finally {
      setRetraining(false)
    }
  }

  useEffect(() => {
    cargarDatos()
  }, [cargarDatos])

  useEffect(() => {
    if (!apriori?.reglas?.length || !chartRef.current) return

    if (chartInstance.current) {
      chartInstance.current.destroy()
    }

    const labels = apriori.reglas.map(
      (r) => `${r.antecedentes.join(' + ')} → ${r.consecuentes.join(' + ')}`
    )
    const lifts = apriori.reglas.map((r) => r.lift_train)
    const confianzas = apriori.reglas.map((r) => Number((r.confianza_train * 100).toFixed(1)))

    chartInstance.current = new Chart(chartRef.current, {
      type: 'bar',
      data: {
        labels,
        datasets: [
          {
            label: 'Lift (veces más probable)',
            data: lifts,
            backgroundColor: '#802bb1',
            borderColor: '#c79be8',
            borderWidth: 1,
            borderRadius: 6,
            yAxisID: 'y',
          },
          {
            label: 'Confianza (%)',
            data: confianzas,
            backgroundColor: 'rgba(199, 155, 232, 0.35)',
            borderColor: '#e4c9f5',
            borderWidth: 1,
            borderRadius: 6,
            yAxisID: 'y1',
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        interaction: { mode: 'index', intersect: false },
        plugins: {
          legend: {
            labels: { color: '#d1d7e0', font: { family: 'Inter, sans-serif', size: 12 } },
          },
          tooltip: {
            backgroundColor: '#241f35',
            titleColor: '#fff',
            bodyColor: '#d1d7e0',
            borderColor: '#564f6f',
            borderWidth: 1,
            callbacks: {
              afterBody: (items) => {
                const r = apriori.reglas[items[0].dataIndex]
                return [
                  `Soporte: ${(r.soporte_train * 100).toFixed(2)}%`,
                  `Lift en Test: ${r.lift_test}x`,
                ]
              },
            },
          },
        },
        scales: {
          x: {
            ticks: { color: '#a9a3c0', font: { size: 11 } },
            grid: { color: 'rgba(86, 79, 111, 0.35)' },
          },
          y: {
            type: 'linear',
            position: 'left',
            beginAtZero: true,
            ticks: { color: '#c79be8' },
            grid: { color: 'rgba(86, 79, 111, 0.35)' },
            title: { display: true, text: 'Lift', color: '#c79be8' },
          },
          y1: {
            type: 'linear',
            position: 'right',
            beginAtZero: true,
            max: 100,
            ticks: { color: '#e4c9f5' },
            grid: { drawOnChartArea: false },
            title: { display: true, text: 'Confianza (%)', color: '#e4c9f5' },
          },
        },
      },
    })

    return () => {
      if (chartInstance.current) chartInstance.current.destroy()
    }
  }, [apriori])

  const metricas = apriori?.resumen_metricas || {}
  const dataset = apriori?.dataset || {}
  const hiper = apriori?.hiperparametros_optimos || {}
  const reglas = apriori?.reglas || []

  const juegosAntecedentes = ['Todos', ...new Set(reglas.flatMap((r) => r.antecedentes))]
  const reglasFiltradas =
    juegoFiltro === 'Todos'
      ? reglas
      : reglas.filter((r) => r.antecedentes.includes(juegoFiltro))

  const topJuegosBarList = (apriori?.top_juegos_frecuentes || []).map((j) => ({
    label: j.nombre,
    value: j.porcentaje_compras,
  }))

  return (
    <>
      <div className="page-head">
        <div className="title-group">
          <h1>Dashboard analítico</h1>
          <span className={`badge ${apriori ? '' : 'badge-neutral'}`}>
            {loading ? 'Cargando...' : apriori ? 'Modelo Apriori activo' : 'Sin datos'}
          </span>
        </div>

        <button
          className="btn btn-primary"
          onClick={handleReentrenar}
          disabled={retraining || loading}
        >
          {retraining ? 'Re-entrenando...' : 'Recalcular modelo'}
        </button>
      </div>

      {error && (
        <p className="alert alert-error" role="alert">
          {error}
        </p>
      )}

      {/* 1. KPIs principales de Reglas de Asociación (Apriori) */}
      <div className="kpis">
        <div className="panel kpi">
          <div className="hint">Lift máximo (Apriori)</div>
          <strong>{metricas.lift_maximo ? `${metricas.lift_maximo}x` : '—'}</strong>
          <div className="hint">Promedio: {metricas.lift_promedio ?? '—'}x (afinidad real)</div>
        </div>

        <div className="panel kpi">
          <div className="hint">Confianza promedio</div>
          <strong>
            {metricas.confianza_promedio
              ? `${(metricas.confianza_promedio * 100).toFixed(1)}%`
              : '—'}
          </strong>
          <div className="hint">Probabilidad de compra conjunta</div>
        </div>

        <div className="panel kpi">
          <div className="hint">Reglas válidas (Lift &gt; 1)</div>
          <strong>{metricas.total_reglas ?? '—'}</strong>
          <div className="hint">
            {metricas.reglas_confirmadas_en_test ?? 0} confirmada(s) en Test
          </div>
        </div>

        <div className="panel kpi">
          <div className="hint">Compras multi-juego</div>
          <strong>
            {dataset.compras_con_multiples_juegos ?? '—'} / {dataset.total_compras ?? '—'}
          </strong>
          <div className="hint">
            Media: {dataset.promedio_juegos_por_compra ?? '—'} juegos por compra
          </div>
        </div>
      </div>

      {/* 2. Visualizaciones y Simulador Interactivo */}
      <div className="dash-grid">
        <Panel
          title="Fuerza de asociación (Lift) vs. Confianza (%)"
          empty={!reglas.length}
          emptyText="Sin reglas generadas. Pulsa 'Recalcular modelo'."
          className="wide"
        >
          <div style={{ height: '270px' }}>
            <canvas ref={chartRef} />
          </div>
        </Panel>

        <Panel
          title="Top 5 ítems frecuentes (Soporte Apriori)"
          empty={!topJuegosBarList.length}
          emptyText="Sin datos de frecuencia."
        >
          <BarList items={topJuegosBarList} suffix="%" />
        </Panel>

        {/* Simulador interactivo a ancho completo */}
        <div style={{ flexBasis: '100%' }}>
          <Panel
            title="Simulador de recomendación en carrito y decisiones comerciales"
            empty={!reglas.length}
            emptyText="No hay reglas disponibles para simular."
          >
            <p className="hint" style={{ marginBottom: '12px' }}>
              Selecciona un videojuego para filtrar qué título recomendar automáticamente:
            </p>
            <div className="pills" style={{ marginTop: 0, marginBottom: '16px' }}>
              {juegosAntecedentes.map((juego) => (
                <button
                  key={juego}
                  type="button"
                  className={'pill-button' + (juegoFiltro === juego ? ' active' : '')}
                  onClick={() => setJuegoFiltro(juego)}
                >
                  {juego}
                </button>
              ))}
            </div>

            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>Si compra (Antecedente)</th>
                    <th>Recomendar (Consecuente)</th>
                    <th>Soporte</th>
                    <th>Confianza</th>
                    <th>Lift Train / Test</th>
                    <th>Decisión comercial</th>
                  </tr>
                </thead>
                <tbody>
                  {reglasFiltradas.map((r, i) => (
                    <tr key={i}>
                      <td>
                        <strong>{r.antecedentes.join(' + ')}</strong>
                      </td>
                      <td style={{ color: 'var(--accent-soft)' }}>
                        <strong>{r.consecuentes.join(' + ')}</strong>
                      </td>
                      <td>{(r.soporte_train * 100).toFixed(2)}%</td>
                      <td>{(r.confianza_train * 100).toFixed(1)}%</td>
                      <td>
                        <span className="badge" style={{ marginRight: '6px' }}>
                          {r.lift_train}x
                        </span>
                        <span className="badge badge-neutral">Test: {r.lift_test}x</span>
                      </td>
                      <td>{r.accion_recomendada}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Panel>
        </div>

        {/* Espacio único reservado para el modelo K-Means de tu compañero */}
        <div style={{ flexBasis: '100%' }}>
          <Panel
            title="Segmentación de usuarios (K-Means — Espacio para compañero)"
            empty={true}
            emptyText="Espacio reservado para integrar el modelo K-Means (/api/ml/kmeans): Coeficiente de Silueta, perfiles de jugadores y alertas de retención."
          />
        </div>
      </div>

      {/* 3. Evaluación técnica y validación del modelo */}
      <section className="panel" aria-label="Evaluación técnica del modelo Apriori">
        <h2>Validación técnica e hiperparámetros óptimos (Apriori)</h2>
        <div className="kpis" style={{ marginBottom: 0 }}>
          <div className="metric">
            <div className="hint">Soporte mínimo óptimo</div>
            <strong>{hiper.min_support ?? '—'}</strong>
          </div>
          <div className="metric">
            <div className="hint">Confianza mínima óptima</div>
            <strong>{hiper.min_confidence ?? '—'}</strong>
          </div>
          <div className="metric">
            <div className="hint">Partición Train / Test</div>
            <strong>
              {dataset.compras_train ?? 0} / {dataset.compras_test ?? 0}
            </strong>
          </div>
          <div className="metric">
            <div className="hint">Combinaciones evaluadas</div>
            <strong>{apriori?.busqueda_hiperparametros?.length ?? 0}</strong>
          </div>
        </div>
      </section>
    </>
  )
}