import { coverClass, money } from '../utils'

// Tarjeta de videojuego. "match" (opcional) es el % de afinidad del recomendador.
export default function GameCard({ game, match }) {
  return (
    <article className="card">
      <div className={coverClass(game.id)}>
        <span>{game.title}</span>
      </div>
      <div className="card-row">
        <span>{game.genre}</span>
        {match !== undefined && <span className="badge">{match}% afín</span>}
      </div>
      <div className="card-row">
        <strong className="price">{money(game.price)}</strong>
      </div>
    </article>
  )
}