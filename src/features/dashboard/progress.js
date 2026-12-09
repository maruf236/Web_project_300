// Owner: Tamim. Pure helpers for the verification progress card (no React).
export function verificationSteps(user) {
  return [
    { key: 'email', label: 'Email verified', done: !!user?.emailVerified, to: '/verify-email' },
    { key: 'phone', label: 'Phone verified', done: !!user?.phoneVerified, to: '/verify-phone' },
    { key: 'identity', label: 'Identity verified by review', done: user?.identityStatus === 'verified', to: '/verification' },
  ]
}
export const progressPercent = (steps) => (steps.length ? Math.round((steps.filter((s) => s.done).length / steps.length) * 100) : 0)
export const nextStep = (user) => verificationSteps(user).find((s) => !s.done) || null
