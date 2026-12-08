// Owner: Sarwar. Pure helpers for payment states (no React) so they can be tested.
import { titleCase } from '../../shared/format.js'

export const PAYMENT_STATES = {
  initiated: { label: 'Waiting for payment', tone: 'warning' },
  confirmed: { label: 'Paid', tone: 'success' },
  failed: { label: 'Failed', tone: 'error' },
  refunded: { label: 'Refunded', tone: 'info' },
}
export const stateInfo = (s) => PAYMENT_STATES[s] || { label: titleCase(s) || 'Unknown', tone: 'info' }
export const isFinal = (s) => s === 'confirmed' || s === 'failed' || s === 'refunded'
export const POLL_MS = 3000   // ask the server again every 3 seconds
export const POLL_MAX = 10    // then give up and tell the user to check payment history (FR-033: only the server's answer counts)
