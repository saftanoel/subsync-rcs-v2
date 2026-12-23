# SubSync

## RCS V2 Working Snapshot

SubSync is an existing personal project that I developed before the Alignerr
RCS V2 submission. It started as university coursework (MPP, Systems and
Software Engineering), and I then continued developing it independently. Its
development history, kept in the original `subsync-app` repository, predates
the RCS V2 submission.

This repository is **not** a new application created for RCS V2, and it is
**not** a GitHub fork. It is a standalone repository that holds a clean
snapshot of the existing project, prepared as a stable, isolated working
baseline for Alignerr Realistic Coding Sessions (RCS) V2.

From December 16, 2026 onward, this is the repository intended for RCS V2
development sessions and related project work. Future RCS V2 changes should be
made here, not in the original, historical development repository.

### Where the snapshot comes from

- **Original repository:** `subsync-app`, which remains separate as the
  historical development repository.
- **Base commit:** `51460363491f4214f28711b73adffa707082195f`, on the original
  repository's local `main` branch.
- **Preparation branch:** `rcs/v2-baseline`, at
  `7b1cfe57ab66684bd4c5d540e0a567bc44220e6c` when the snapshot was prepared.
- **Uncommitted preparation changes:** the exported working tree also
  contained intentional changes that had not been committed: dependency
  updates, documentation, third-party notices and the removal of two unused
  files.

The RCS baseline was prepared locally and was not pushed to the original
repository. The original repository's public `main` branch reflects an earlier
state of the project. It does not contain this RCS baseline and is not
identical to this snapshot.

### Why the history starts with one commit

This repository starts with a single parentless commit,
`ba5de63c5a19e138fe9411c35a29700bf5f83e66`. The snapshot was deliberately
published with a clean, independent Git history, and the original
repository's commits were not imported. Besides the exported working tree,
that commit adds the root `LICENSE` and the snapshot-specific README text.

The commit records the packaging and publication of the prepared snapshot on
December 16, 2026. It is not the date SubSync was created, and it does not
represent the project's development history.

The original `subsync-app` repository is maintained separately as the
historical development repository. Its public `main` branch represents an
earlier published state. The local `rcs/v2-baseline` preparation branch was
never pushed to GitHub and is not included in this snapshot.

## Overview

SubSync is a full-stack personal subscription and recurring-expense manager.
Users register, log in and keep track of their own subscriptions (service,
category, cost, billing cycle, next payment date, value rating) and the
payments made for each one, with dashboard totals and charts.

- **Backend:** Python, FastAPI, SQLAlchemy 2 (SQLite), Strawberry GraphQL, WebSockets, PyJWT, passlib/bcrypt
- **Frontend:** React 18, TypeScript, Vite 7, Tailwind CSS, shadcn/ui components, Framer Motion, Recharts
- **Tests:** pytest (backend), Vitest + Testing Library (frontend), Playwright smoke tests (optional)

The RCS V2 baseline in this repository is **local and offline**: it runs
entirely on one machine and does not use any hosted service.

---

## Provenance

SubSync is my personal project. I conceived it and wrote the backend myself.
The frontend started from code generated with Lovable, described below, which
I have since modified and extended. The project started as coursework for a
university course (MPP, Systems/Software Engineering), and I continued it
independently afterwards. No university, professor or teammate owns the code.
Third-party material in the project is described below.

**Frontend origin (Lovable).** The first version of the frontend was generated
with [Lovable](https://lovable.dev), an AI app builder, in April 2026. The
exact generation date was not recorded. The earliest record is the first
commit of the original `subsync-app` repository,
`01a8bd941f439f5209cf632103aa7f16c8935a3d`, dated April 2, 2026. That commit
already contained the generated frontend at the repository root: the Vite,
React, TypeScript and Tailwind setup, the shadcn/ui components, first versions
of the SubSync pages, contexts and subscription components, the logo, and
Lovable-specific development packages. The frontend was moved into
`frontend/` on April 18, 2026.

Since then I have modified most of the generated application files and added
new ones, including the payment history, the API client and the theme toggle.
Some generated files are still unchanged; they are listed in
[`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md). The Lovable-specific
packages and files (`lovable-tagger`, `lovable-agent-playwright-config`,
`playwright-fixture.ts`, `public/placeholder.svg` and links to Lovable's Open
Graph image) were removed in November 2026, and the package was renamed from
the template default, `vite_react_shadcn_ts`, to `subsync-frontend`.

**Lovable terms.** The Lovable Terms of Service in force in April 2026 were
the version dated January 19, 2026, effective January 20, 2026. Under those
terms, content and code generated through Lovable, including applications
created with it, is "Customer Data". As between Lovable and the user, the user
owns Customer Data and the AI Output generated through the service, subject to
third-party rights in underlying models, training data or outputs. Lovable
keeps ownership of its own platform, tools and templates ("Lovable
Materials"), which exclude Customer Data. The terms also give Lovable a
licence to use Customer Data, other than personal data, for its own business
purposes unless the user opts out.

On that basis I treat the SubSync code generated for this project as mine and
license it under MIT with the rest of the project. The terms do not say
whether generic starter files that are still unchanged are Customer Data or
Lovable Materials, so that classification is unresolved, and no ownership of
Lovable Materials is claimed. The Lovable terms give no rights in third-party
material.

**Third-party notices.** The UI component files that came with the scaffold
(all of `frontend/src/components/ui/`, plus `frontend/src/hooks/use-toast.ts`,
`frontend/src/hooks/use-mobile.tsx` and `frontend/src/lib/utils.ts`) are
derived from [shadcn/ui](https://github.com/shadcn-ui/ui) and remain under its
MIT license. The logo was generated with an AI image tool; which tool was not
recorded. See [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md) (a copy for
the frontend is in
[`frontend/THIRD_PARTY_NOTICES.md`](frontend/THIRD_PARTY_NOTICES.md)). The
SubSync project license (see "License" below) does not relicense third-party
material.

The RCS baseline was prepared on the `rcs/v2-baseline` branch of the original
`subsync-app` repository, starting from local commit `5146036`. See "RCS V2
Working Snapshot" above for the exact commits. The original repository's
development history is not included in this snapshot.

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

## Removed or disabled in this baseline

To keep the RCS baseline away from security-focused functionality, the
following **pre-existing** features were **removed from the RCS baseline
only**. They are not part of this snapshot; they remain in the development
history of the original `subsync-app` repository. This is a technical
preparation choice ("Option 2"); whether it is required or sufficient under
the RCS policy has **not been confirmed by Alignerr** (see below).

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

The results below come from fresh installs in a clean export of the prepared
RCS baseline's final dependencies, on one macOS (Apple Silicon) machine, on
December 16, 2026. Before publication, the backend, Vitest, TypeScript,
ESLint, build, Playwright smoke and npm audit checks were repeated on a clean
copy of this snapshot, with the same results. Other operating systems, other
Python and Node versions, and deployment environments have not been tested.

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
before the RCS baseline, `backend/subsync.db` and `subsync.db` at the
repository root, including when they are named with a relative URL such as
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
   touches them, or must they be removed? Is removal in the RCS baseline,
   with the original history kept in the separate `subsync-app` repository,
   acceptable?
2. Does the coursework origin, together with the Lovable frontend scaffold,
   affect eligibility?
3. Should the project be submitted with its full development history, or as a
   clean snapshot repository? This repository follows the clean-snapshot
   approach; Alignerr has not confirmed a preference.
4. Is history that contains retired development credentials acceptable? This
   concerns the original repository's history, which is not included in this
   snapshot.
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

The frontend began as code generated with Lovable in April 2026, as described
under "Provenance". This license does not claim ownership of Lovable Materials
or of third-party code, and it covers the logo only to the extent that I hold
rights in it.
