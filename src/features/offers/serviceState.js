// Owner: Ali. The Service ON/OFF state now comes from /api/auth/me (riderStatus + serviceOn), so nobody has to guess.
export const initialService = (user) => (user?.riderStatus === 'verified' ? !!user.serviceOn : null)
export const serviceLabel = (on) => (on === null ? 'not available until your rider approval is complete' : on ? 'ON (students can find your offers)' : 'OFF (your offers are hidden)')
