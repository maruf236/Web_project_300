# Responsive and cross-browser QA (A12)
Owner: Ali. Two parts: what a program can check (already done, runs in `npm test`) and what a person must try.

## 1. Automatic (src/features/map/qa.audit.test.js, 9 checks)
No fixed width wider than a 360 px phone; tables only inside the scrolling `DataTable`; viewport meta allows zoom; nothing needs hover; no browser feature that older browsers lack; the map has an explicit height and a keyboard alternative; multi-column layouts collapse to one column on phones; the menu collapses on phones. (The audit was checked by planting four mistakes: it caught all of them.)

## 2. By hand (nobody has done this yet)
Test on: Chrome on Android, Safari on iPhone, Chrome and Firefox and Edge on a computer. Widths: 360 px (phone), 768 px (tablet), 1280 px (laptop). Zoom to 200% once. Use the keyboard only (Tab, Enter, Escape) on one screen group.

| Screen group | Screens | Check | Chrome Android | Safari iPhone | Chrome PC | Firefox PC | Edge PC |
|---|---|---|---|---|---|---|---|
| Visitor | `/`, `/how-it-works`, `/register`, `/login`, `/verify-email`, `/verify-phone` | no sideways scrolling, buttons reachable, errors readable | | | | | |
| Verification | `/verification`, `/verification/upload`, `/rider`, `/officer` | file picker opens the camera or gallery on phones; PDF and image preview work | | | | | |
| Rider | `/offers`, `/offers/new` | map can be tapped; the form is usable with the keyboard open | | | | | |
| Student | `/search`, `/book/...`, `/bookings`, `/pay/...`, `/payments` | route drawing by tapping; countdown readable; table scrolls sideways inside its box | | | | | |
| Trips | `/trips/start/...`, `/trips/...`, `/trips` | location permission asked once; timer keeps running; End ride dialog | | | | | |
| Cases | `/complaints`, `/notifications` | forms, file input, dialogs | | | | | |
| Admin | `/admin`, `/admin/*` | tables scroll; dialogs fit the screen | | | | | |

Write OK, or the problem, in each cell. Things that usually break: the map on a small screen (give it room), dialogs taller than the screen, date-time fields (different on every browser), the GPS permission prompt on Safari.
