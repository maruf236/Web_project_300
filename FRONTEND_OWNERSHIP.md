# Frontend ownership (no shared files = no Git conflicts)
| Member | Folder | Branch |
|---|---|---|
| Sarwar | `package.json`, config files, `index.html`, `src/main.jsx`, `src/App.jsx`, `src/index.css`, `src/shared/**` | `frontend-sarwar` |
| Tamim | `src/features/auth/**` (later: verification, profile, dashboard, notifications) | `frontend-tamim` |
| Ali | `src/features/map/**` (later: offers, search, bookings, landing) | `frontend-ali` |

Docs: each person owns the file in `docs/` that carries their name.
Rule: edit only your own folder. Need a change elsewhere? Ask the owner.
Commit order: Sarwar first (the scaffold), then Tamim and Ali; each Pull Request only contains that person's files.
