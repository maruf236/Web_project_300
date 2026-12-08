// Shown after bKash sends the user back. The URL is NEVER trusted: we ask the server for the real payment state (FR-033).
import { useEffect, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { Alert, Card, Spinner } from '../../shared/ui/index.js'
import { formatBdt } from '../../shared/format.js'
import { friendlyError } from '../../shared/errors.js'
import { getPaymentStatus } from './paymentsApi.js'
import { POLL_MAX, POLL_MS, isFinal } from './paymentStatus.js'

export default function PaymentResultPage() {
  const [params] = useSearchParams()
  const bookingId = params.get('bookingId')
  const [result, setResult] = useState({ state: 'checking' })

  useEffect(() => {
    if (!bookingId) { setResult({ state: 'missing' }); return }
    let alive = true, tries = 0, timer
    const check = async () => {
      try {
        const r = await getPaymentStatus(bookingId)
        if (!alive) return
        if (isFinal(r.state)) { setResult(r); return }
        tries += 1
        if (tries >= POLL_MAX) { setResult({ state: 'timeout' }); return }
        setResult({ state: 'checking' }); timer = setTimeout(check, POLL_MS)
      } catch (e) { alive && setResult({ state: 'error', message: friendlyError(e) }) }
    }
    check()
    return () => { alive = false; clearTimeout(timer) }
  }, [bookingId])

  const s = result.state
  return (
    <div className="mx-auto max-w-lg">
      <Card title="Payment result">
        {s === 'checking' && <p className="flex items-center gap-2 text-sm"><Spinner /> Confirming your payment with bKash...</p>}
        {s === 'confirmed' && <Alert variant="success" title="Payment confirmed">We received {formatBdt(result.amountBdt)}. Your booking is confirmed.</Alert>}
        {s === 'failed' && <Alert variant="error" title="Payment failed">No money was taken, or it will be returned. You can try again if your seat hold has not expired.</Alert>}
        {s === 'refunded' && <Alert variant="info" title="Payment refunded">This payment was refunded.</Alert>}
        {s === 'timeout' && <Alert variant="warning" title="Still waiting">We have not received confirmation yet. Check your payment history in a few minutes. Do not pay again until you have checked.</Alert>}
        {s === 'error' && <Alert variant="error">{result.message}</Alert>}
        {s === 'missing' && <Alert variant="error">No booking was given for this payment.</Alert>}
        <div className="mt-3 flex gap-4 text-sm">
          <Link className="text-brand underline" to="/payments">Payment history</Link>
          <Link className="text-brand underline" to="/dashboard">Dashboard</Link>
        </div>
      </Card>
    </div>
  )
}
