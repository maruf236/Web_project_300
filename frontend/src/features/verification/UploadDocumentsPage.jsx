// T8 (student) and T9 (professional): the backend says which documents each account type needs.
import { Link } from 'react-router-dom'
import { Alert, Card, FullPageSpinner } from '../../shared/ui/index.js'
import { useApi } from '../../shared/hooks.js'
import { friendlyError } from '../../shared/errors.js'
import DocumentRow from './DocumentRow.jsx'
import { getStatus } from './verificationApi.js'
import { statusInfo } from './statusInfo.js'

export default function UploadDocumentsPage() {
  const { data: s, error, loading, reload } = useApi(getStatus, [])
  if (loading) return <FullPageSpinner />
  if (error) return <Alert variant="error">{friendlyError(error)}</Alert>
  const byType = Object.fromEntries(s.documents.map((d) => [d.docType, d]))
  const who = s.category === 'student' ? 'student' : 'professional'
  return (
    <div className="mx-auto max-w-3xl space-y-4">
      <Card title={`Identity documents (${who})`}>
        <p className="mb-3 text-sm">Review status: <strong>{statusInfo(s.identityStatus).label}</strong>. {statusInfo(s.identityStatus).text}</p>
        {!s.workEmailChecked && (
          <Alert variant="warning" title="Your email is not confirmed yet">
            Your {who === 'student' ? 'institutional' : 'official'} email must be confirmed with the link we sent before your identity can be approved. <Link className="underline" to="/verify-email">Confirm it now</Link>.
          </Alert>
        )}
        <p className="mb-3 text-xs text-slate-600">Uploading a document does not approve it. An authorised officer checks every file. A student ID alone is not enough.</p>
        <ul className="space-y-3">
          {s.identity.required.map((t) => <DocumentRow key={t} docType={t} doc={byType[t]} needsUpload={s.identity.toUpload.includes(t)} onUploaded={reload} />)}
        </ul>
      </Card>
      <p className="text-sm">Want to offer rides? <Link className="text-brand underline" to="/rider">Set up your motorcycle and licence</Link>.</p>
    </div>
  )
}
