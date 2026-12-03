# SplitSafe

Shared-expense tracking and splitting web app (CS424 Secure Software Design and Development project).
Server-rendered Node.js/Express application with a SQLite database.

## Run it locally

Requirements: **Node.js 24.7 or later** (uses the built-in `node:sqlite` and `crypto.argon2`). No Docker or database server needed.

```bash
cd app
npm install                 # if registry.npmjs.org is blocked on your network: add --registry=https://registry.yarnpkg.com
cp .env.example .env        # then put a fresh secret in SESSION_SECRET:
node -e "console.log(require('crypto').randomBytes(32).toString('hex'))"
npm run seed                # creates data/splitsafe.db with fake users and groups
npm start                   # http://localhost:3000
```

Demo accounts (fake data, password `demo-password-2026` for all): `alice@example.test`, `bob@example.test`,
`carol@example.test`, `dave@example.test`. Alice organizes "Flat 12B" (with Bob and Carol), Bob organizes
"Trip to Tabarka" (with Alice and Dave), and Dave has a private group used for access-control tests.

Emails (password reset, invitations, lockout notices) are not sent: they are written to `data/outbox/`.

## Tests

```bash
npm test                    # unit + integration tests (permission matrix, security behaviour)
npm run test:coverage       # coverage report in coverage/ (NFR-17 threshold on src/money.js)
npm run audit               # npm audit, fails on high/critical (NFR-29)
```

## Layout

| Path | What |
|---|---|
| `src/app.js` | Express app: security headers, rate limits, sessions, CSRF, routes, error pages |
| `src/authz.js` | Central authorization service (deny by default, membership/ownership checks) |
| `src/validation.js` | zod allow-list schemas for every input |
| `src/money.js` | Integer-cent money, equal split (largest remainder), balances, settle-up plan |
| `src/security.js` | Argon2id hashing, tokens, CSRF, safe redirects, CSV escaping |
| `src/sessionStore.js` | SQLite session store |
| `src/routes/` | `auth.js` (register/login/reset/password), `groups.js` (groups, expenses, settlements, invitations) |
| `src/db/schema.sql` | Schema, including the append-only audit-log triggers |
| `views/` | EJS templates (auto-escaped `<%= %>` only for user data) |
| `test/` | Vitest + Supertest tests |

## Design choices that differ from the suggested stack

* **SQLite (built-in `node:sqlite`) instead of PostgreSQL + Prisma**: one-command local setup with no Docker; all queries are still parameterized prepared statements.
* **Plain JavaScript (ES modules) instead of TypeScript**: smaller project, no build step; input types are enforced at runtime by zod.
* **Node's built-in `crypto.argon2` instead of an argon2 npm package**: no native add-on to compile.
* **Own synchronizer-token CSRF middleware** (`src/security.js`) instead of a CSRF package: about 20 lines, works for both urlencoded and multipart forms.
