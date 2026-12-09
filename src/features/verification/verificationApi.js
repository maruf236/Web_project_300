// Owner: Tamim. All of these endpoints exist in the Flask backend (app/routes/verification.py).
import { apiBlob, get, post, api } from '../../shared/api/client.js'
import { buildUploadForm } from './docRules.js'

export const getStatus = () => get('/api/verification/status')
// -> { category, identityStatus, workEmailChecked, identity:{required,toUpload}, rider:{status,required,toUpload,hasVehicle,vehicle}, documents:[{id,docType,label,status,rejectReason,expiresOn,uploadedAt}] }
export const uploadDocument = (v) => post('/api/verification/documents', buildUploadForm(v))
export const saveVehicle = (v) => api('/api/verification/vehicle', { method: 'PUT', body: { reg_no: v.regNo.trim(), model: v.model?.trim() || undefined } })

// officer side
export const getQueue = () => get('/api/verification/queue')
export const claimDocument = (id) => post(`/api/verification/documents/${id}/claim`, {})
export const reviewDocument = (id, decision, reason) => post(`/api/verification/documents/${id}/review`, { decision, reason: reason?.trim() || undefined })
export const fetchDocumentFile = (id) => apiBlob(`/api/verification/documents/${id}/file`)
