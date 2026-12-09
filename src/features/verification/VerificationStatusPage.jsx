import { Link } from 'react-router-dom'
import { Alert, Button, Card } from '../../shared/ui/index.js'
import { useAuth } from '../../shared/auth/AuthContext.jsx'
import { verificationSteps } from '../dashboard/progress.js'
import { PROVIDER_EVIDENCE, evidenceFor, statusInfo } from './statusInfo.js'

const badge = { success: 'bg-green-100 text-green-800', error: 'bg-red-100 text-red-800', warning: 'bg-amber-100 text-amber-900', info: 'bg-sky-100 text-sky-900' }

export default function VerificationStatusPage() {
  const { user } = useAuth()
  const info = statusInfo(user.identityStatus)
  const steps = verificationSteps(user)
  return (
    <div className="mx-auto max-w-3xl space-y-4">
      <Card title="Your verification">
        <ol className="space-y-2 text-sm">
          {steps.map((s) => (
            <li key={s.key} className="flex items-center justify-between rounded border border-slate-200 px-3 py-2">
              <span>{s.done ? 'Done: ' : 'To do: '}{s.label}</span>
              {!s.done && s.key !== 'identity' && <Link className="text-brand underline" to={s.to}>Do it now</Link>}
            </li>
          ))}
        </ol>
      </Card>
      <Card title="Identity review">
        <p className="mb-3"><span className={`rounded-full px-3 py-1 text-sm font-semibold ${badge[info.tone]}`}>{info.label}</span></p>
        <p className="mb-3 text-sm text-slate-700">{info.text}</p>
        {user.identityStatus === 'reverification_required' && <Alert variant="warning">Your provider functions are switched off until you re-verify.</Alert>}
        <h3 className="mb-1 text-sm font-semibold">Documents you will need ({user.category})</h3>
        <ul className="mb-3 list-disc pl-5 text-sm text-slate-700">{evidenceFor(user.category).map((e) => <li key={e}>{e}</li>)}</ul>
        <h3 className="mb-1 text-sm font-semibold">To offer rides you also need</h3>
        <ul className="mb-4 list-disc pl-5 text-sm text-slate-700">{PROVIDER_EVIDENCE.map((e) => <li key={e}>{e}</li>)}</ul>
        <div className="flex flex-wrap gap-2">
          <Link to="/verification/upload"><Button>Upload identity documents</Button></Link>
          <Link to="/rider"><Button variant="secondary">Rider and vehicle setup</Button></Link>
        </div>
        <p className="mt-2 text-xs text-slate-600">Uploading a document never approves it automatically. An authorised officer reviews every submission (FR-008).</p>
      </Card>
    </div>
  )
}
