import PanelApriori from '../components/PanelApriori'
import PanelKMeans from '../components/PanelKMeans'

export default function Dashboard() {
  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '24px' }}>
      <div className="page-head" style={{ marginBottom: 0 }}>
        <div className="title-group">
          <h1>Dashboard analítico</h1>
          <span className="badge">Modelos Apriori + K-Means activos</span>
        </div>
      </div>

      <PanelApriori />
      <PanelKMeans />
    </div>
  )
}