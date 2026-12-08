// A10: how it works: steps, rules and questions. Public (no login needed). FAQ uses <details>, which works with keyboard and screen readers.
import { Link } from 'react-router-dom'
import { Card } from '../../shared/ui/index.js'
import { FAQ, RULES, STEPS } from './content.js'

export default function HowItWorksPage() {
  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <h1 className="text-2xl font-bold text-brand">How RIDEVAI works</h1>
      <Card title="Step by step">
        <ol className="space-y-3">
          {STEPS.map((s, i) => (
            <li key={s.title} className="text-sm"><p className="font-semibold">{i + 1}. {s.title}</p><p className="text-slate-700">{s.text}</p></li>
          ))}
        </ol>
      </Card>
      <Card title="The rules">
        <dl className="space-y-2 text-sm">{RULES.map((r) => <div key={r.label}><dt className="font-semibold">{r.label}</dt><dd className="text-slate-700">{r.text}</dd></div>)}</dl>
      </Card>
      <Card title="Questions">
        <div className="space-y-2">
          {FAQ.map((f) => (
            <details key={f.q} className="rounded border border-slate-200 p-3 text-sm"><summary className="cursor-pointer font-medium">{f.q}</summary><p className="mt-2 text-slate-700">{f.a}</p></details>
          ))}
        </div>
      </Card>
      <p className="text-sm"><Link className="text-brand underline" to="/register">Create an account</Link> or <Link className="text-brand underline" to="/login">log in</Link>.</p>
    </div>
  )
}
