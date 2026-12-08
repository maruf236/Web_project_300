import { useState } from 'react'
import { Alert, Button, Card, DataTable, FullPageSpinner, Modal } from '../../shared/ui/index.js'
import { useApi } from '../../shared/hooks.js'
import { formatBdt, formatDateTime } from '../../shared/format.js'
import { friendlyError } from '../../shared/errors.js'
import { listPayments } from './paymentsApi.js'
import { stateInfo } from './paymentStatus.js'

const badge = { success: 'bg-green-100 text-green-800', error: 'bg-red-100 text-red-800', warning: 'bg-amber-100 text-amber-900', info: 'bg-sky-100 text-sky-900' }

export default function PaymentHistoryPage() {
  const { data, error, loading } = useApi(listPayments, [])
  const [receipt, setReceipt] = useState(null)
  if (loading) return <FullPageSpinner />
  if (error) {
    return <Card title="Payment history"><Alert variant="info">{error.status === 404 ? 'Payment history is not available yet.' : friendlyError(error)}</Alert></Card>
  }
  const columns = [
    { key: 'createdAt', header: 'Date', render: (r) => formatDateTime(r.createdAt) },
    { key: 'trip', header: 'Trip', render: (r) => `${r.origin} to ${r.destination}` },
    { key: 'amountBdt', header: 'Amount', render: (r) => formatBdt(r.amountBdt) },
    { key: 'state', header: 'Status', render: (r) => { const i = stateInfo(r.state); return <span className={`rounded-full px-2 py-1 text-xs font-semibold ${badge[i.tone]}`}>{i.label}</span> } },
    { key: 'receipt', header: '', render: (r) => <Button variant="ghost" className="!py-1" onClick={() => setReceipt(r)}>Receipt</Button> },
  ]
  return (
    <Card title="Payment history">
      <DataTable columns={columns} rows={data} empty="You have not made any payments yet." />
      <Modal open={!!receipt} title="Payment receipt" onClose={() => setReceipt(null)}>
        {receipt && (
          <dl className="mb-4 space-y-1 text-sm">
            <div className="flex justify-between"><dt>Trip</dt><dd>{receipt.origin} to {receipt.destination}</dd></div>
            <div className="flex justify-between"><dt>Amount</dt><dd>{formatBdt(receipt.amountBdt)}</dd></div>
            <div className="flex justify-between"><dt>Status</dt><dd>{stateInfo(receipt.state).label}</dd></div>
            <div className="flex justify-between"><dt>Date</dt><dd>{formatDateTime(receipt.createdAt)}</dd></div>
            <div className="flex justify-between"><dt>bKash reference</dt><dd className="font-mono">{receipt.gatewayPaymentId || '-'}</dd></div>
          </dl>
        )}
        <div className="flex gap-2"><Button onClick={() => window.print()}>Print</Button><Button variant="secondary" onClick={() => setReceipt(null)}>Close</Button></div>
      </Modal>
    </Card>
  )
}
