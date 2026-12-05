import { useCallback, useEffect, useMemo, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { crudApi } from '../api/crud'
import DataTable from '../components/DataTable'
import EntityForm from '../components/EntityForm'

const PAGE_SIZE = 10 // registros por página
// Pantalla CRUD genérica: sirve para cualquier tabla definida en entities.js
export default function CrudPage({ entity }) {
  const api = useMemo(() => crudApi(entity), [entity])
  const [params] = useSearchParams()
  const q = (params.get('q') || '').toLowerCase()

  const [rows, setRows] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')
  const [page, setPage] = useState(1)
  const [editing, setEditing] = useState(null) // null = formulario cerrado, {} = registro nuevo

  const load = useCallback(async () => {
    setLoading(true)
    setError('')
    try {
      setRows(await api.list())
    } catch (e) {
      setError(e.message)
    } finally {
      setLoading(false)
    }
  }, [api])

  useEffect(() => {
    load()
  }, [load])

  const isNew = editing && editing[entity.idField] === undefined

  const save = async (data) => {
    if (isNew) await api.create(data)
    else await api.update(editing[entity.idField], data)
    setMessage(`${entity.singular[0].toUpperCase()}${entity.singular.slice(1)} ${isNew ? 'creado' : 'actualizado'} correctamente.`)
    setEditing(null)
    await load()
  }

  const remove = async (row) => {
    if (!window.confirm(`¿Eliminar ${entity.singular} "${row[entity.titleField]}"?`)) return
    try {
      await api.remove(row[entity.idField])
      setMessage(`Se eliminó el ${entity.singular}.`)
      await load()
    } catch (e) {
      setError(e.message)
    }
  }

  const visible = rows.filter(
    (r) => !q || Object.values(r).some((v) => String(v).toLowerCase().includes(q)),
  )

  const pages = Math.max(1, Math.ceil(visible.length / PAGE_SIZE))
  const current = Math.min(page, pages)
  const pageRows = visible.slice((current - 1) * PAGE_SIZE, current * PAGE_SIZE)

  return (
    <>
      <div className="page-head">
        <h1>Gestión de {entity.label.toLowerCase()}</h1>
        <button className="btn btn-primary" onClick={() => { setMessage(''); setEditing({}) }}>
          Nuevo {entity.singular}
        </button>
      </div>

      {message && <p className="alert" role="status">{message}</p>}
      {error && <p className="alert alert-error" role="alert">{error}</p>}

      <div className="crud">
        <section className="panel crud-table" aria-label={`Listado de ${entity.label.toLowerCase()}`}>
          {loading ? (
            <p className="hint">Cargando...</p>
          ) : (
            <>
              <DataTable
                entity={entity}
                rows={pageRows}
                onEdit={(row) => { setMessage(''); setEditing(row) }}
                onDelete={remove}
              />
              <div className="pager">
                <span className="hint">
                  Total: {visible.length} registros{q ? ` (de ${rows.length})` : ''}
                </span>
                <div className="row-actions">
                  <button className="btn btn-sm" onClick={() => setPage(current - 1)} disabled={current === 1}>
                    Anterior
                  </button>
                  <span className="hint">Página {current} de {pages}</span>
                  <button className="btn btn-sm" onClick={() => setPage(current + 1)} disabled={current === pages}>
                    Siguiente
                  </button>
                </div>
              </div>
            </>
          )}
        </section>
        <section className="panel crud-form" aria-label="Formulario">
          {editing ? (
            <EntityForm
              key={isNew ? 'nuevo' : editing[entity.idField]}
              title={isNew ? `Nuevo ${entity.singular}` : `Editar ${entity.singular}`}
              fields={entity.fields}
              initial={editing}
              onSave={save}
              onCancel={() => setEditing(null)}
            />
          ) : (
            <p className="hint">Pulsa "Nuevo" o "Editar" en una fila para abrir el formulario aquí.</p>
          )}
        </section>
      </div>
    </>
  )
}