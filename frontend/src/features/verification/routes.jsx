// Owner: Tamim. Verification screens (Weeks 2-3).
import { RequireAuth, RequireContactVerified, RequireRole } from '../../shared/auth/guards.jsx'
import VerificationStatusPage from './VerificationStatusPage.jsx'
import UploadDocumentsPage from './UploadDocumentsPage.jsx'
import RiderPage from './RiderPage.jsx'
import OfficerConsolePage from './OfficerConsolePage.jsx'
import { canReview } from './docRules.js'

export const verificationRoutes = [
  { path: '/verification', element: <RequireAuth><VerificationStatusPage /></RequireAuth> },
  { path: '/verification/upload', element: <RequireContactVerified><UploadDocumentsPage /></RequireContactVerified> },   // uploads need verified email + phone (FR-002)
  { path: '/rider', element: <RequireContactVerified><RiderPage /></RequireContactVerified> },
  { path: '/officer', element: <RequireRole staffRoles={['verification_officer', 'admin']}><OfficerConsolePage /></RequireRole> },
]
export const verificationNav = [
  { to: '/verification', label: 'Verification', visible: (u) => !!u },
  { to: '/rider', label: 'Rider setup', visible: (u) => !!u },
  { to: '/officer', label: 'Review documents', visible: canReview },
]
