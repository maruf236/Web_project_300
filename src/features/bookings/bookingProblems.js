// Owner: Ali (A11). One plain-language screen for every reason a booking can fail.
// bookingProblems.test.js checks that EVERY code the booking API and the login guards can return has a screen here.
const SEARCH = { to: '/search', label: 'Search again' }

export const PROBLEMS = {
  SEAT_TAKEN: { title: 'Someone just booked this seat', text: 'Another student confirmed this ride a moment before you. No payment was taken. Please look for another ride.', action: SEARCH },
  NO_MATCH: { title: 'This ride no longer fits your route', text: 'The rider\'s position or route changed, so your route is no longer fully covered. No payment was taken.', action: SEARCH },
  OFFER_UNAVAILABLE: { title: 'This ride is no longer available', text: 'The rider turned Service off, cancelled the offer, or the departure time has passed. No payment was taken.', action: SEARCH },
  ALREADY_BOOKED: { title: 'You already booked this ride', text: 'You have a booking on this offer. You can pay for it or see its status in My bookings.', action: { to: '/bookings', label: 'See my bookings' } },
  IDEMPOTENCY_MISMATCH: { title: 'This page is out of date', text: 'Please go back to the search and start the booking again.', action: SEARCH },
  CONTACT_UNVERIFIED: { title: 'Confirm your email and phone first', text: 'You can book as soon as your email and phone number are confirmed.', action: { to: '/verification', label: 'Open my verification' } },
  IDENTITY_UNVERIFIED: { title: 'Your identity is not verified yet', text: 'Only verified students can book. An officer has to approve your documents first.', action: { to: '/verification', label: 'Open my verification' } },
  SUSPENDED: { title: 'Your account is suspended', text: 'You cannot book while your account is suspended.', action: { to: '/login', label: 'Back to log in' } },
  NETWORK: { title: 'No connection', text: 'We could not reach the server. Your booking was not lost; try again when you are online.', retry: true, action: { to: '/bookings', label: 'See my bookings' } },
}
export const PROBLEM_CODES = Object.keys(PROBLEMS)

export const problemFor = (err) => PROBLEMS[err?.code] || {
  title: 'We could not complete this step', text: err?.message || 'Please try again.', action: SEARCH,
}
