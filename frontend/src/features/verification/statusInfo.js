// Owner: Tamim. Pure helpers for the 5 verification statuses (FR-009) and the evidence list (FR-003, FR-005, FR-007).
import { titleCase } from '../../shared/format.js'

export const VERIFICATION_STATUS = {
  pending: { label: 'Pending review', tone: 'warning', text: 'Your documents have not been reviewed yet. You will get a notification when a decision is made.' },
  verified: { label: 'Verified', tone: 'success', text: 'Your identity is verified. All features for your account type are available.' },
  rejected: { label: 'Rejected', tone: 'error', text: 'Your documents were rejected. Check the reason, correct the problem and submit again.' },
  reverification_required: { label: 'Re-verification required', tone: 'warning', text: 'Some evidence has expired or must be checked again. Provider features stay off until you re-verify.' },
  suspended: { label: 'Suspended', tone: 'error', text: 'Your account is suspended. Contact the administrator to find out why and when it ends.' },
}
export const statusInfo = (s) => VERIFICATION_STATUS[s] || { label: titleCase(s) || 'Unknown', tone: 'info', text: '' }

export const EVIDENCE = {
  student: ['National ID (NID), front and back', 'Student ID card', 'Institutional email (.ac.bd or .edu.bd), confirmed by link', 'Proof of current enrolment dated this semester'],
  professional: ['National ID (NID), front and back', 'Official work email (confirmed by link)', 'Employer ID card or appointment letter', 'Evidence of current employment status'],
}
// Needed by anyone who wants to OFFER rides (students too, after rider approval)
export const PROVIDER_EVIDENCE = ['Valid motorcycle driving licence', 'Motorcycle registration (blue book)', 'Other applicable vehicle documents']
export const evidenceFor = (category) => EVIDENCE[category] || []
