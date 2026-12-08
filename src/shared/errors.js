// Owner: Sarwar. One place that turns backend error codes into messages a user understands.
const MAP = {
  CONTACT_UNVERIFIED: 'Please verify your email and phone number first.',
  IDENTITY_UNVERIFIED: 'Your identity has not been verified yet.',
  PROVIDER_NOT_APPROVED: 'Your rider and vehicle are not approved yet, so you cannot offer rides.',
  SERVICE_OFF: 'Turn Service ON before sharing your location.',
  SUSPENDED: 'Your account is suspended.',
  SEAT_TAKEN: 'That seat was just taken. Please search again.',
  NO_MATCH: 'This offer no longer matches your route.',
  OFFER_UNAVAILABLE: 'This offer is no longer available.',
  ALREADY_BOOKED: 'You already have a booking on this offer.',
  NETWORK: 'Cannot reach the server. Check your connection and try again.',
}
export const friendlyError = (e) => MAP[e?.code] || e?.message || 'Something went wrong. Please try again.'
