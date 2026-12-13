import { useCallback, useEffect, useRef, useState } from 'react'
import { getApriori, retrainApriori } from '../api/analytics'
import { Panel, BarList } from './Panel'
import Chart from 'chart.js/auto'

const compactCardStyle = {
  background: 'rgba(17, 14, 28, 0.65)',
  border: '1px solid rgba(255, 255, 255, 0.07)',
  borderRadius: '10px',
  padding: '12px 14px',
}

export default function PanelApriori() {
  const [apriori, setApriori] = useState(null)
  const [loading, setLoading] = useState(true)
  const [retraining, setRetraining] = useState(false)
  const [error, setError] = useState('')
  const [juegoFiltro, setJuegoFiltro] = useState('Todos')

  const chartRef = useRef(null)
  const chartInstance = useRef(null)
  const retryTimer = useRef(null)

  const cargarDatos = useCallback(async (intento = 0) => {
    setLoading(true)
    if (intento === 0) setError('')
    try {
      const data = await getApriori()
      setApriori(data)
      setError('')
      setLoading(false)
    } catch (e) {
      if (intento < 6) {
        retryTimer.current = setTimeout(() => cargarDatos(intento + 1), 1500)
      } else {
        setError(e.message)
        setLoading(false)
      }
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
    cargarDatos(0)
    return () => {
      if (retryTimer.current) clearTimeout(retryTimer.current)
    }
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
            backgroundColor: 'rgba(168, 85, 247, 0.85)',
            borderColor: '#c084fc',
            borderWidth: 1,
            borderRadius: 5,
            yAxisID: 'y',
          },
          {
            label: 'Confianza (%)',
            data: confianzas,
            backgroundColor: 'rgba(34, 211, 238, 0.72)',
            borderColor: '#67e8f9',
            borderWidth: 1,
            borderRadius: 5,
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
            labels: { color: '#e2e8f0', font: { family: 'Inter, sans-serif', size: 11 } },
          },
          tooltip: {
            backgroundColor: '#1e1b2e',
            titleColor: '#fff',
            bodyColor: '#e2e8f0',
            borderColor: 'rgba(168, 85, 247, 0.45)',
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
            ticks: { color: '#94a3b8', font: { size: 10 } },
            grid: { color: 'rgba(148, 163, 184, 0.12)' },
          },
          y: {
            type: 'linear',
            position: 'left',
            beginAtZero: true,
            ticks: { color: '#c084fc', font: { size: 10 } },
            grid: { color: 'rgba(148, 163, 184, 0.12)' },
            title: { display: true, text: 'Lift', color: '#c084fc', font: { size: 11 } },
          },
          y1: {
            type: 'linear',
            position: 'right',
            beginAtZero: true,
            max: 100,
            ticks: { color: '#22d3ee', font: { size: 10 } },
            grid: { drawOnChartArea: false },
            title: { display: true, text: 'Confianza (%)', color: '#22d3ee', font: { size: 11 } },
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
    <div style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
      {/* 1. Cabecera y 4 KPIs principales */}
      <section className="panel" style={{ marginBottom: 0, padding: '18px 20px' }}>
        <div
          style={{
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'center',
            flexWrap: 'wrap',
            gap: '10px',
            marginBottom: '14px',
          }}
        >
          <div>
            <h2 style={{ margin: 0, fontSize: '1.08rem' }}>Reglas de Asociación (Apriori)</h2>
            <p className="hint" style={{ margin: '3px 0 0 0', fontSize: '0.8rem' }}>
              Patrones de compra conjunta basados en Soporte, Confianza y Lift con validación Train / Test.
            </p>
          </div>

          <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
            <span className="hint" style={{ fontSize: '0.8rem' }}>
              {loading ? 'Conectando con Python...' : 'Modelo Apriori activo'}
            </span>
            <button
              className="btn btn-primary"
              style={{ padding: '7px 14px', fontSize: '0.82rem' }}
              onClick={handleReentrenar}
              disabled={retraining || loading}
            >
              {retraining ? 'Re-entrenando...' : 'Recalcular'}
            </button>
          </div>
        </div>

        {error && (
          <p className="alert alert-error" role="alert">
            {error}
          </p>
        )}

        <div className="kpis" style={{ marginBottom: 0, gap: '12px' }}>
          <div style={compactCardStyle}>
            <div className="hint" style={{ fontSize: '0.76rem' }}>Lift máximo (Apriori)</div>
            <strong
              style={{
                display: 'block',
                fontSize: '1.25rem',
                margin: '3px 0 2px 0',
                color: '#c084fc',
              }}
            >
              {metricas.lift_maximo ? `${metricas.lift_maximo}x` : '—'}
            </strong>
            <div className="hint" style={{ fontSize: '0.74rem' }}>
              Promedio: {metricas.lift_promedio ?? '—'}x (afinidad real)
            </div>
          </div>

          <div style={compactCardStyle}>
            <div className="hint" style={{ fontSize: '0.76rem' }}>Confianza promedio</div>
            <strong
              style={{
                display: 'block',
                fontSize: '1.25rem',
                margin: '3px 0 2px 0',
                color: '#22d3ee',
              }}
            >
              {metricas.confianza_promedio
                ? `${(metricas.confianza_promedio * 100).toFixed(1)}%`
                : '—'}
            </strong>
            <div className="hint" style={{ fontSize: '0.74rem' }}>
              Probabilidad de compra conjunta
            </div>
          </div>

          <div style={compactCardStyle}>
            <div className="hint" style={{ fontSize: '0.76rem' }}>Reglas válidas (Lift &gt; 1)</div>
            <strong
              style={{
                display: 'block',
                fontSize: '1.25rem',
                margin: '3px 0 2px 0',
                color: '#fbbf24',
              }}
            >
              {metricas.total_reglas ?? '—'}
            </strong>
            <div className="hint" style={{ fontSize: '0.74rem' }}>
              {metricas.reglas_confirmadas_en_test ?? 0} confirmada(s) en Test
            </div>
          </div>

          <div style={compactCardStyle}>
            <div className="hint" style={{ fontSize: '0.76rem' }}>Compras multi-juego</div>
            <strong style={{ display: 'block', fontSize: '1.25rem', margin: '3px 0 2px 0' }}>
              {dataset.compras_con_multiples_juegos ?? '—'} / {dataset.total_compras ?? '—'}
            </strong>
            <div className="hint" style={{ fontSize: '0.74rem' }}>
              Media: {dataset.promedio_juegos_por_compra ?? '—'} juegos por compra
            </div>
          </div>
        </div>
      </section>

      {/* 2. Gráfico Lift vs. Confianza + Top 5 ítems frecuentes */}
      <div className="dash-grid" style={{ marginBottom: 0, gap: '14px' }}>
        <Panel
          title="Fuerza de asociación (Lift) vs. Confianza (%)"
          empty={!reglas.length}
          emptyText={loading ? 'Cargando reglas...' : "Sin reglas generadas. Pulsa 'Recalcular'."}
          className="wide"
        >
          <div style={{ height: '215px' }}>
            <canvas ref={chartRef} />
          </div>
        </Panel>

        <Panel
          title="Top 5 ítems frecuentes (Soporte Apriori)"
          empty={!topJuegosBarList.length}
          emptyText={loading ? 'Cargando frecuencias...' : 'Sin datos de frecuencia.'}
        >
          <BarList items={topJuegosBarList} suffix="%" />
        </Panel>
      </div>

      {/* 3. Simulador interactivo con botones filtro y tabla */}
      <Panel
        title="Simulador de recomendación en carrito y decisiones comerciales"
        empty={!reglas.length}
        emptyText={loading ? 'Cargando simulador...' : 'No hay reglas disponibles para simular.'}
      >
        <p className="hint" style={{ marginBottom: '10px', fontSize: '0.8rem' }}>
          Selecciona un videojuego para filtrar qué título recomendar automáticamente:
        </p>
        <div className="pills" style={{ marginTop: 0, marginBottom: '12px', gap: '6px' }}>
          {juegosAntecedentes.map((juego) => (
            <button
              key={juego}
              type="button"
              className={'pill-button' + (juegoFiltro === juego ? ' active' : '')}
              style={{ padding: '5px 12px', fontSize: '0.8rem' }}
              onClick={() => setJuegoFiltro(juego)}
            >
              {juego}
            </button>
          ))}
        </div>

        <div className="table-wrap">
          <table style={{ fontSize: '0.84rem' }}>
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
                  <td style={{ color: '#22d3ee' }}>
                    <strong>{r.consecuentes.join(' + ')}</strong>
                  </td>
                  <td>{(r.soporte_train * 100).toFixed(2)}%</td>
                  <td style={{ color: '#e2e8f0' }}>
                    <strong>{(r.confianza_train * 100).toFixed(1)}%</strong>
                  </td>
                  <td>
                    <span
                      className="badge"
                      style={{
                        marginRight: '6px',
                        padding: '2px 8px',
                        fontSize: '0.75rem',
                        background: 'rgba(168, 85, 247, 0.22)',
                        color: '#d8b4fe',
                        border: '1px solid rgba(168, 85, 247, 0.45)',
                      }}
                    >
                      {r.lift_train}x
                    </span>
                    <span
                      className="badge badge-neutral"
                      style={{
                        padding: '2px 8px',
                        fontSize: '0.75rem',
                        background: 'rgba(34, 211, 238, 0.14)',
                        color: '#67e8f9',
                        border: '1px solid rgba(34, 211, 238, 0.35)',
                      }}
                    >
                      Test: {r.lift_test}x
                    </span>
                  </td>
                  <td>{r.accion_recomendada}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Panel>

      {/* 4. Validación técnica e hiperparámetros óptimos */}
      <section
        className="panel"
        style={{ marginBottom: 0, padding: '16px 20px' }}
        aria-label="Evaluación técnica del modelo Apriori"
      >
        <h2 style={{ fontSize: '1.02rem', marginBottom: '12px' }}>
          Validación técnica e hiperparámetros óptimos (Apriori)
        </h2>
        <div className="kpis" style={{ marginBottom: 0, gap: '12px' }}>
          <div style={compactCardStyle}>
            <div className="hint" style={{ fontSize: '0.76rem' }}>Soporte mínimo óptimo</div>
            <strong style={{ display: 'block', fontSize: '1.15rem', marginTop: '3px', color: '#c084fc' }}>
              {hiper.min_support ?? '—'}
            </strong>
          </div>
          <div style={compactCardStyle}>
            <div className="hint" style={{ fontSize: '0.76rem' }}>Confianza mínima óptima</div>
            <strong style={{ display: 'block', fontSize: '1.15rem', marginTop: '3px', color: '#22d3ee' }}>
              {hiper.min_confidence ?? '—'}
            </strong>
          </div>
          <div style={compactCardStyle}>
            <div className="hint" style={{ fontSize: '0.76rem' }}>Partición Train / Test</div>
            <strong style={{ display: 'block', fontSize: '1.15rem', marginTop: '3px' }}>
              {dataset.compras_train ?? 0} / {dataset.compras_test ?? 0}
            </strong>
          </div>
          <div style={compactCardStyle}>
            <div className="hint" style={{ fontSize: '0.76rem' }}>Combinaciones evaluadas</div>
            <strong style={{ display: 'block', fontSize: '1.15rem', marginTop: '3px', color: '#fbbf24' }}>
              {apriori?.busqueda_hiperparametros?.length ?? 0}
            </strong>
          </div>
        </div>
      </section>
    </div>
  )
}