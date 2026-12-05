import { money, show } from '../utils'

function Cell({ value, column }) {
  if (column.format === 'money') return money(value)
  if (column.format === 'status') {
    return <span className={'badge' + (value === 'Activo' ? '' : ' badge-neutral')}>{show(value)}</span>
  }
  return show(value)
}

// Tabla genérica: las columnas vienen de entities.js
export default function DataTable({ entity, rows, onEdit, onDelete }) {
  if (rows.length === 0) return <p className="hint">No hay registros para mostrar.</p>

  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            {entity.columns.map((c) => (
              <th key={c.name}>{c.label}</th>
            ))}
            <th>Acciones</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => {
            const name = row[entity.titleField]
            return (
              <tr key={row[entity.idField]}>
                {entity.columns.map((c) => (
                  <td key={c.name}>
                    <Cell value={row[c.name]} column={c} />
                  </td>
                ))}
                <td>
                  <div className="row-actions">
                    <button className="btn btn-outline btn-sm" aria-label={`Editar ${name}`} onClick={() => onEdit(row)}>
                      Editar
                    </button>
                    <button className="btn btn-sm" aria-label={`Eliminar ${name}`} onClick={() => onDelete(row)}>
                      Eliminar
                    </button>
                  </div>
                </td>
              </tr>
            )
          })}
        </tbody>
      </table>
    </div>
  )
}