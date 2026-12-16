# SubSync

SubSync is a full-stack personal subscription and recurring-expense manager.
Users register, log in and keep track of their own subscriptions (service,
category, cost, billing cycle, next payment date, value rating) and the
payments made for each one, with dashboard totals and charts.

- **Backend:** Python, FastAPI, SQLAlchemy 2 (SQLite), Strawberry GraphQL, WebSockets, PyJWT, passlib/bcrypt
- **Frontend:** React 18, TypeScript, Vite 7, Tailwind CSS, shadcn/ui components, Framer Motion, Recharts
- **Tests:** pytest (backend), Vitest + Testing Library (frontend), Playwright smoke tests (optional)

This repository is a **clean submission snapshot** of the existing SubSync
project: it contains the current state of its `rcs/v2-baseline` branch, a
**local, offline baseline** prepared for Alignerr Realistic Coding Sessions
(RCS) V2. It runs entirely on one machine and does not use any hosted service.
The snapshot was created as a single initial commit; this does not mean the
codebase was written in one commit. The project's development history remains
in the original, separate repository (see "Provenance").

---

## Provenance

SubSync is my personal project. I conceived it and wrote the backend and the
application logic myself. It started as coursework for a university course
(MPP, Systems/Software Engineering), and I continued it independently
afterwards. No university, professor, teammate or third party owns the code.

**Frontend scaffold attribution.** The frontend was initially generated from a
[Lovable](https://lovable.dev) React + Vite + shadcn/ui template. That
scaffold supplied the project layout, the UI component library under
`frontend/src/components/ui/`, and tooling configuration (Vite, Tailwind,
ESLint, TypeScript). The application features built on top of it —
subscription management, payments, the API integration, contexts and pages —
are my own work. Leftover template metadata was removed and the package was
renamed from the template default to `subsync-frontend`.

**Third-party notices.** The UI component files that came with the scaffold
(all of `frontend/src/components/ui/`, plus `frontend/src/hooks/use-toast.ts`,
`frontend/src/hooks/use-mobile.tsx` and `frontend/src/lib/utils.ts`) are
derived from [shadcn/ui](https://github.com/shadcn-ui/ui) and remain under its
MIT license. See [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md). The
SubSync project license (see "License" below) does not relicense those files.

**Lovable terms.** The exact Lovable terms that applied when the scaffold was
generated have not yet been established and are still being investigated.

The `rcs/v2-baseline` branch was prepared from local commit `5146036` of the
original repository, whose `main` branch preserves the full development
history. That history is not included in this snapshot.

---

## What works in this baseline

- Registration and **username/password login** (bcrypt-hashed passwords,
  expiring JWT access tokens, `USER` and `ADMIN` roles).
- **Per-user ownership** of subscriptions and payments over REST and GraphQL;
  `ADMIN` can read all users' data.
- Subscription create/read/update/delete over REST (validated with Pydantic) and
  GraphQL; payments added and removed over GraphQL.
- Dashboard totals, charts, paginated subscription table and detail view.
- Read-only offline cache of the last loaded subscriptions per user
  (`localStorage`); changes require the server.
- WebSocket live updates (`/ws`, token required).
- Repeatable synthetic seed data.

## Removed or disabled in this branch

To keep the RCS baseline away from security-focused functionality, the
following **pre-existing** features were **removed from this branch only**.
They remain in the history on the original repository's `main` branch. This
is a technical preparation choice
("Option 2"); whether it is required or sufficient under the RCS policy has
**not been confirmed by Alignerr** (see below).

| Removed | Notes |
|---|---|
| Multi-step login (e-mail one-time code via Resend, security question) | Replaced by ordinary username/password login |
| Password-reset e-mails and reset page | No e-mail delivery in the local baseline |
| Login rate limiting and lockout state | Part of the multi-step login |
| MongoDB chat, audit logging, behaviour flagging, admin "flagged users" panel | MongoDB is no longer a dependency |
| Unused permission tables | Roles remain |
| Old deployment wiring (hosted API fallback, Vercel config, remote fonts) | The app only talks to `localhost` |
| Ad-hoc scripts that called the old hosted deployment or modified a real database | Replaced by the isolated test suite and `seed.py` |

**Disabled by default:** the admin-only synthetic data generator
(`SUBSYNC_ENABLE_GENERATOR=1` enables it; its panel appears only for admins).

---

## Requirements

| Tool | Version |
|---|---|
| Python | 3.12 (`backend/.python-version`). Validated with 3.12.16, see below |
| Node.js | `^20.19` or `>=22.12` (Vite 7). `.nvmrc` selects Node 22. Validated with 22.24.0, see below |
| npm | 10+ (validated with 10.9.9) |
| Chromium (optional) | Only for `npm run test:e2e`; skipped when absent |

### Validated versions

The results below come from fresh installs in a clean export of this branch's
final dependency baseline, on one macOS (Apple Silicon) machine, on
December 16, 2026. Other operating systems, other Python and Node versions,
and deployment environments have not been tested.

- **Backend, Python 3.12.16.** `pip install -r requirements-dev.txt`
  completed without errors, `pip check` reported no broken requirements, and
  `pytest` passed all 63 tests. `requirements.txt` constrains `graphql-core`
  to `>=3.2,<3.3`: the current `strawberry-graphql` (0.289.x) also accepts
  graphql-core 3.3, and with 3.3 its import of
  `graphql.execution.ExecutionContext` fails.
- **Frontend, Node.js 22.24.0 with npm 10.9.9**, React Router 7.18.7 and
  Vitest 3.2.6. `npm ci` from the lockfile; Vitest: 12 tests passed;
  TypeScript check passed; ESLint: 0 errors and the 10 existing warnings;
  production build passed; Playwright: the 3 existing smoke tests passed
  (Playwright 1.59.1 with its Chromium build 1217). In addition, 7 React
  Router 7 regression checks (navbar and page links, login, registration,
  logout, the dashboard redirect, the 404 fallback, and browser back/forward)
  passed against mocked API responses. They ran from a temporary test file in
  an isolated copy and are not included in this repository.
- **Dependency audit.** `npm audit --omit=dev`: 0 findings. Full
  `npm audit`: 3 remaining findings (2 critical, 1 moderate), all in the
  development-only Vitest 3 dependency chain (`vitest`, `tinypool`,
  `@vitest/mocker`). They are not part of the production build.

Earlier runs used Python 3.9.6 (recorded in `requirements-lock-py39.txt`) and
Node 26.0.0.

No Docker, MongoDB, e-mail service or network access is needed at runtime.

## Local setup

```bash
# Backend
cd backend
python3.12 -m venv .venv
.venv/bin/pip install -r requirements-dev.txt   # runtime + test dependencies (version ranges)
cp .env.example .env
# Edit .env and set SECRET_KEY, e.g. the output of:
#   python3 -c "import secrets; print(secrets.token_urlsafe(32))"

# Frontend
cd ../frontend
npm ci
```

`requirements-lock-py39.txt` is an exact freeze of the Python 3.9.6
environment the tests ran with. It is a record of that environment, not a
Python 3.12 lock.

## Running

```bash
scripts/dev-backend.sh --seed   # seeds demo data, then serves http://localhost:8000
scripts/dev-frontend.sh         # serves http://localhost:8080
```

`--seed` is optional and safe to repeat. To seed without starting the server,
run `scripts/dev-backend.sh --seed-only`. Both forms load `backend/.env`,
which must set `SECRET_KEY`. The API documentation is at
`http://localhost:8000/docs`.

**Database.** By default the backend uses `backend/var/subsync_dev.db`. The
directory is created automatically and ignored by git. Set `DATABASE_URL` to
use another location. The application refuses to use the database files from
before this branch, `backend/subsync.db` and `subsync.db` at the repository
root, including when they are named with a relative URL such as
`sqlite:///./subsync.db`. The check compares paths and file metadata only; it
never opens either file.

**Configuration** (all optional except `SECRET_KEY`; see `backend/.env.example`
and `frontend/.env.example`): `APP_ENV`, `DATABASE_URL`, `CORS_ORIGINS`,
`ACCESS_TOKEN_EXPIRE_MINUTES`, `SUBSYNC_ENABLE_GENERATOR`, `VITE_API_URL`,
`VITE_WS_URL`. By default, CORS allows the Vite dev server (port 8080) and
`npm run preview` (port 4173) on both `localhost` and `127.0.0.1`.

## Synthetic demo users

`scripts/dev-backend.sh --seed-only` (or `--seed`) creates fictional data
only:

| Username | Role | Data |
|---|---|---|
| `demo_user` | USER | 9 subscriptions, 27 payments |
| `demo_user2` | USER | 4 subscriptions, 12 payments |
| `demo_admin` | ADMIN | 2 subscriptions, 6 payments; can read everyone's |

All three use the local development password `subsync-demo`. The addresses use
the reserved `example.invalid` domain. The seed refuses to run with
`APP_ENV=production`.

## Tests and verification

```bash
scripts/verify.sh         # all safe checks
scripts/verify.sh --e2e   # plus Playwright smoke tests (skips without Chromium)
```

`verify.sh` runs:

1. Backend tests (`pytest`, run from `backend/`). Only `backend/tests/` is
   collected. Every test uses an in-memory SQLite database, a file-based
   database URL aborts the run, and non-loopback network connections are
   blocked.
2. Frontend tests (`vitest`).
3. TypeScript check (`tsc --noEmit`).
4. ESLint (errors fail; the existing warnings are reported).
5. Production build (`vite build`).
6. A scan of `frontend/dist` that fails on references to the old hosted
   backend, tunnels or remote fonts, and lists every remaining absolute URL.
7. A metadata-only check that `backend/subsync.db` and the root `subsync.db`,
   if present, were not modified.

It installs nothing and contacts no external service or package registry:
the frontend steps run through `npm run` scripts and the Playwright runner
uses the local `node_modules/.bin/playwright`. Use `PYTHON=...` to
choose the interpreter (default `backend/.venv/bin/python`).

Individual commands: `cd backend && pytest`; `cd frontend && npm test`,
`npm run typecheck`, `npm run lint`, `npm run build`, `npm run test:e2e`.

---

## Known limitations

These are existing gaps, documented rather than fixed in this baseline:

- **Money** is stored as floating-point numbers, and **dates** as `YYYY-MM-DD`
  strings.
- **Alembic migrations are out of date.** The two revisions have no common
  base and do not match the current models. Tables are created with
  `create_all` at startup.
- **Dashboard totals** add up `monthlyCost` regardless of billing cycle, cover
  only the rows loaded so far, and "annual" is monthly × 12.
- The **weekly chart** shows generated, illustrative values, and the detail
  view's compound-interest projection uses incorrect maths.
- **GraphQL mutations** do not apply the validation the REST endpoints use.
- **Pagination** has no explicit sort order. Sorting in the table applies only
  to loaded rows. The payment history keeps its own copy of the list, which can
  go stale.
- **Offline mode** is a read-only cache with no queued changes or sync.
- When enabled, the **data generator** creates subscriptions with no owner and
  pushes them to every connected client.
- Deleting a subscription has no confirmation step.
- ESLint reports 10 warnings: 7 from shadcn component files (fast refresh)
  and 3 hook-dependency warnings in `SubscriptionContext`. TypeScript `strict`
  mode is off.
- The production bundle is a single ~930 kB chunk.
- Some code comments in the frontend and backend are still in Romanian. All
  user-facing UI text is in English, and a Vitest guard
  (`src/test/english-ui.test.ts`) fails if Romanian appears outside code
  comments in the frontend source.

## Open RCS eligibility questions (not yet confirmed by Alignerr)

1. May existing defensive features stay in a project if no session work
   touches them, or must they be removed? Is removal on a branch, with `main`
   preserved, acceptable?
2. Does the coursework origin, together with the Lovable frontend scaffold,
   affect eligibility?
3. Should the project be submitted as this branch with its full history, or
   as a clean snapshot repository?
4. Is history that contains retired development credentials acceptable?
5. Do the RCS package mirrors carry the required Python and npm packages, and
   are exact pins or ranges preferred?
6. Which exact Node 22.x version is installed? Is a Chromium build available
   offline?
7. Would PostgreSQL support count as meaningful milestone work?

No external approval of this project or of these choices is implied.

## License

The SubSync project code in this repository is licensed under the
[MIT License](LICENSE), Copyright (c) 2026 George-Manuel Safta. The license
covers the SubSync code that I own and have the right to license.

Third-party material is not relicensed by it and remains subject to its own
notices and licenses:

- Files derived from [shadcn/ui](https://github.com/shadcn-ui/ui) (all of
  `frontend/src/components/ui/`, plus `frontend/src/hooks/use-toast.ts`,
  `frontend/src/hooks/use-mobile.tsx` and `frontend/src/lib/utils.ts`) remain
  under the shadcn/ui MIT license, reproduced in
  [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md).
- npm and PyPI dependencies are not included in this repository. They are
  installed from `frontend/package-lock.json` and `backend/requirements*.txt`
  and are distributed under their own licenses.

The frontend was originally generated from a Lovable starter template, as
disclosed under "Provenance". This license does not claim ownership of Lovable
platform materials or of third-party code. The exact Lovable terms that applied
when the scaffold was generated are still being investigated.
