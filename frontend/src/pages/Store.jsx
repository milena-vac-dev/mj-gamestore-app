import { useEffect, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { crudApi } from '../api/crud'
import { getRecommendations } from '../api/analytics'
import { entities } from '../entities'
import { money } from '../utils'
import GameCard from '../components/GameCard'

const gamesApi = crudApi(entities.games)

// view="all" muestra solo el catálogo; view="foryou" muestra las recomendaciones.
export default function Store({ view = 'all' }) {
  const [games, setGames] = useState([])
  const [rec, setRec] = useState({ reasons: [], items: [] })
  const [genre, setGenre] = useState('Todos')
  const [error, setError] = useState('')
  const [params] = useSearchParams()
  const q = (params.get('q') || '').toLowerCase()
  const isForYou = view === 'foryou'

  useEffect(() => {
    setError('')
    if (isForYou) {
      getRecommendations().then(setRec).catch((e) => setError(e.message))
    } else {
      gamesApi.list().then(setGames).catch((e) => setError(e.message))
    }
  }, [isForYou])

  const genres = ['Todos', ...new Set(games.map((g) => g.genre))]
  const catalog = games.filter(
    (g) =>
      (genre === 'Todos' || g.genre === genre) &&
      (!q || `${g.title} ${g.genre}`.toLowerCase().includes(q)),
  )
  const recs = rec.items.filter((g) => !q || `${g.title} ${g.genre}`.toLowerCase().includes(q))
  const featured = rec.items[0]

  return (
    <>
      {error && <p className="alert alert-error">{error}</p>}

      {isForYou && (
        <>
          {featured && !q && (
            <section className="hero">
              <div className="panel hero-text">
                <span className="badge badge-self">Recomendado para ti</span>
                <h1>{featured.title}</h1>
                <p>Te lo sugerimos porque tu historial se parece al de jugadores que eligieron títulos similares.</p>
                <strong className="price">{money(featured.price)}</strong>
              </div>
              <div className="hero-art cover cover-0" aria-hidden="true" />
            </section>
          )}

          {rec.reasons.length > 0 && !q && (
            <section className="panel reasons">
              <h2>¿Por qué estas recomendaciones?</h2>
              <div className="pills">
                {rec.reasons.map((r) => (
                  <span key={r} className="pill">
                    {r}
                  </span>
                ))}
              </div>
            </section>
          )}

          <section className="block">
            <h2>Basado en tus compras</h2>
            {recs.length === 0 ? (
              <p className="hint">Aún no hay recomendaciones.</p>
            ) : (
              <div className="grid-cards">
                {recs.map((g) => (
                  <GameCard key={g.id} game={g} match={g.match} />
                ))}
              </div>
            )}
          </section>
        </>
      )}

      {!isForYou && (
        <section className="block" style={{ marginTop: 0 }}>
          <h2>Catálogo</h2>
          <div className="pills" role="group" aria-label="Filtrar por género">
            {genres.map((g) => (
              <button
                key={g}
                className={'pill pill-button' + (g === genre ? ' active' : '')}
                aria-pressed={g === genre}
                onClick={() => setGenre(g)}
              >
                {g}
              </button>
            ))}
          </div>
          {catalog.length === 0 ? (
            <p className="hint">No hay videojuegos para mostrar.</p>
          ) : (
            <div className="grid-cards">
              {catalog.map((g) => (
                <GameCard key={g.id} game={g} />
              ))}
            </div>
          )}
        </section>
      )}
    </>
  )
}