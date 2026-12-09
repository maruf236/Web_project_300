// Owner: Tamim. The backend has no profile endpoint yet. Proposed: PATCH /api/profile { full_name } -> updated user.
import { patch } from '../../shared/api/client.js'
export const updateProfile = (fields) => patch('/api/profile', fields)
