// Owner: Ali (A10). The words on the public pages. The numbers come from the same constants the app uses, and
// content.test.js compares them with the backend, so the page can never promise a rule the system does not follow.
import { BASE_RATE_BDT_PER_KM } from '../map/routeUtils.js'

export const SEAT_HOLD_MINUTES = 10     // backend: HOLD_MINUTES in app/services/booking_rules.py
export const MATCH_PERCENT = 80         // backend: MATCH_MIN_BPS = 8000 in app/services/matching.py
export const MIN_ROAD_KM = 1            // backend: MIN_ROAD_DISTANCE_M = 1000 in app/services/matching.py

export const STEPS = [
  { title: 'Create an account and verify it', text: 'Students register with their institutional email (.ac.bd or .edu.bd). Professionals and officials register with their work email. Everyone confirms email and phone, then an officer reviews the documents. Uploading a document never approves it by itself.' },
  { title: 'Riders share a trip they already make', text: 'Approved riders (licence, motorcycle registration and identity checked) publish a fixed route, a time and one passenger seat. They can turn Service ON or OFF at any time.' },
  { title: 'Students search by route', text: `You only see rides whose route fully covers your route, where the rider matches at least ${MATCH_PERCENT}% of the route, and the rider is at least ${MIN_ROAD_KM} km from you by road.` },
  { title: 'Book, then pay with bKash', text: `You see the rider, route, time and the final fare before you confirm. Your seat is held for ${SEAT_HOLD_MINUTES} minutes while you pay. bKash is the only way to pay.` },
  { title: 'Ride, with an automatic trip record', text: 'Start the ride when the passenger has boarded. The route is recorded while the page is open, and the trip is saved in your history automatically.' },
  { title: 'If something goes wrong', text: 'Cancel with a reason, send a complaint, or report a no-show with evidence. The other person can respond and appeal, and every decision is recorded.' },
]

export const RULES = [
  { label: 'Fare', text: `BDT ${BASE_RATE_BDT_PER_KM} for every kilometre of YOUR trip. A rider may charge that, less, or nothing.` },
  { label: 'Payment', text: 'bKash only. Cash is not accepted and a typed transaction number is never proof of payment.' },
  { label: 'Who can ride', text: 'Verified college and university students can book and offer rides. Professionals and officials can offer rides only. School students are not supported.' },
  { label: 'No-shows', text: 'A cancellation is never a no-show. Three confirmed no-shows suspend an account for two months. An accusation alone never suspends anyone.' },
  { label: 'Your data', text: 'Identity documents are stored privately and only the officer assigned to your case can open them. Your live location is never shown to people who are not part of your trip.' },
]

export const FAQ = [
  { q: 'Who can use RIDEVAI?', a: 'Verified students of colleges and universities in Bangladesh, and approved professionals or officials who want to share a ride they already plan to make.' },
  { q: 'Can a professional book a ride?', a: 'No. Professional and official accounts can offer rides only. The system blocks booking for them.' },
  { q: 'How is the fare worked out?', a: `It is BDT ${BASE_RATE_BDT_PER_KM} multiplied by the kilometres of your own trip, times the price the rider chose. You see the final amount before you confirm.` },
  { q: 'What if the rider cancels?', a: 'Your booking is cancelled and you are told. No other rider is assigned automatically, and a cancellation never counts as a no-show.' },
  { q: 'What if GPS tracking stops?', a: 'The trip is never deleted. A web page cannot track reliably when the browser is closed or the phone is locked. A trip nobody ends is sent for review.' },
  { q: 'Where do I see my payments and trips?', a: 'After you log in: Payments for what you paid, My trips for your trip history, and Notifications for updates.' },
]
