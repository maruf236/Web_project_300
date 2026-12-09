// Owner: Tamim. Pure rules for the upload and review screens (no React). The backend repeats every check.
export const MAX_FILE_BYTES = 5 * 1024 * 1024
export const ACCEPT = '.pdf,.jpg,.jpeg,.png'
const OK_TYPES = ['application/pdf', 'image/jpeg', 'image/png']

export const DOC_LABELS = {
  nid: 'National ID (NID)', student_id: 'Student ID card', enrolment: 'Current enrolment proof',
  employer_id: 'Employer ID or appointment letter', status_evidence: 'Employment status evidence',
  licence: 'Motorcycle driving licence', bike_reg: 'Motorcycle registration (blue book)', vehicle_doc: 'Other vehicle document',
}
export const docLabel = (t) => DOC_LABELS[t] || t

// Licence and registration need an expiry date (FR-010). Some others may carry one. NID and student ID do not.
export const expiryMode = (t) => (['licence', 'bike_reg'].includes(t) ? 'required' : ['enrolment', 'status_evidence', 'employer_id', 'vehicle_doc'].includes(t) ? 'optional' : 'none')

export const isoDate = (d) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`

export function validateUpload({ file, docType, expiresOn }, today = new Date()) {
  if (!file) return 'Choose a file first.'
  if (!file.size) return 'The file is empty.'
  if (file.size > MAX_FILE_BYTES) return 'The file is larger than 5 MB.'
  if (!/\.(pdf|jpe?g|png)$/i.test(file.name || '') || (file.type && !OK_TYPES.includes(file.type))) return 'Only PDF, JPEG or PNG files are accepted.'
  const mode = expiryMode(docType)
  if (mode === 'required' && !expiresOn) return 'Enter the expiry date shown on the document.'
  if (expiresOn) {
    if (!/^\d{4}-\d{2}-\d{2}$/.test(expiresOn) || Number.isNaN(new Date(expiresOn).getTime())) return 'Enter a valid expiry date.'
    if (expiresOn <= isoDate(today)) return 'This document has already expired.'
  }
  return null
}

export function validateReview({ decision, reason }) {
  if (!['verified', 'rejected'].includes(decision)) return 'Choose approve or reject.'
  if (decision === 'rejected' && String(reason || '').trim().length < 3) return 'Give a reason when rejecting a document.'
  if (String(reason || '').length > 500) return 'The reason is too long (500 characters at most).'
  return null
}

// What the backend lets each staff role do. The backend enforces it; this only decides who sees the menu item.
export const canReview = (u) => !!u && ['verification_officer', 'admin'].includes(u.staffRole)

export function buildUploadForm({ file, docType, expiresOn }) {
  const fd = new FormData()
  fd.append('doc_type', docType)
  fd.append('file', file)
  if (expiresOn) fd.append('expires_on', expiresOn)
  return fd
}
