// A11: the screen shown when a booking cannot be made. Always says what happened to the money and what to do next.
import { Link } from 'react-router-dom'
import { Button, Card } from '../../shared/ui/index.js'
import { problemFor } from './bookingProblems.js'

export default function BookingProblem({ error, onRetry }) {
  const p = problemFor(error)
  return (
    <div className="mx-auto max-w-lg">
      <Card title={p.title}>
        <p role="alert" className="mb-4 text-sm">{p.text}</p>
        <div className="flex flex-wrap items-center gap-3">
          {p.retry && onRetry && <Button onClick={onRetry}>Try again</Button>}
          <Link to={p.action.to}><Button variant={p.retry ? 'secondary' : 'primary'}>{p.action.label}</Button></Link>
          <Link className="text-sm text-brand underline" to="/dashboard">Dashboard</Link>
        </div>
      </Card>
    </div>
  )
}
