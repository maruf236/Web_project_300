import { Link } from 'react-router-dom'
import { Card } from '../ui/Layout.jsx'

export const NotFound = () => (
  <Card title="Page not found"><p className="mb-3 text-sm">This page does not exist.</p><Link className="text-brand underline" to="/">Go to Home</Link></Card>
)
export const Forbidden = () => (
  <Card title="Access denied"><p className="mb-3 text-sm">Your account type is not allowed to open this page.</p><Link className="text-brand underline" to="/">Go to Home</Link></Card>
)
