// Recuadro del dashboard. Si no hay datos muestra un espacio vacío con el texto indicado.
export function Panel({ title, empty, emptyText, children, className = '' }) {
  return (
    <section className={`panel ${className}`} aria-label={title}>
      <h2>{title}</h2>
      {empty ? <div className="empty">{emptyText}</div> : children}
    </section>
  )
}

// Barras horizontales simples para listas [{ label, value }]
export function BarList({ items, suffix = '' }) {
  const max = Math.max(...items.map((i) => Number(i.value) || 0), 1)
  return (
    <ul className="bar-list">
      {items.map((i) => (
        <li key={i.label}>
          <span>{i.label}</span>
          <div className="bar">
            <div style={{ width: `${((Number(i.value) || 0) / max) * 100}%` }} />
          </div>
          <strong>
            {i.value}
            {suffix}
          </strong>
        </li>
      ))}
    </ul>
  )
}