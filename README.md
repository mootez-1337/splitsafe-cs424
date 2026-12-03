# SplitSafe

[![ci](https://github.com/mootez-1337/splitsafe-cs424/actions/workflows/ci.yml/badge.svg)](https://github.com/mootez-1337/splitsafe-cs424/actions/workflows/ci.yml)

**A secure shared-expense web app, built step by step from user needs to a hardened implementation.**
Course project for *CS424 Secure Software Design and Development* (MedTech), by Mootez Benslimen.

Groups such as flatmates or friends on a trip record shared costs. SplitSafe splits them exactly, in integer cents, and shows who owes whom.
The project's real subject is **how its security evolved**:

![Security journey](design/journey.png)

<p align="center">
  <img src="evidence/demo/02-group-page.png" width="49%" alt="Group page">
  <img src="evidence/demo/06-xss-escaped.png" width="49%" alt="Stored XSS shown as text">
</p>

---

## Demo

▶ **[Demo video (2 min)](evidence/demo/splitsafe-demo.mp4)**: normal use, then six attacks against the running app. Each one is blocked:

| Attack | System response |
|---|---|
| Edit someone else's expense / open another group by changing the URL | **403** / **404** (central authorization, deny by default) |
| Stored XSS in an expense description | Shown as text, **0 alerts** (escaped output + strict CSP) |
| CSRF from a page on another port | **403**, data kept (synchronizer token) |
| HTML file renamed `receipt.png` | **400** (type read from the file's bytes) |
| Five wrong passwords | Generic error, **account locked** 15 min, owner emailed |
| SQL injection, mass assignment ([D6](deliverables/D6_SplitSafe_Secure_Implementation_1.pdf)) | Stored as text / extra fields ignored |

The video was recorded by [`app/scripts/record-demo.mjs`](app/scripts/record-demo.mjs). The D6 attacks are in [`app/scripts/d6-attacks.mjs`](app/scripts/d6-attacks.mjs).
Both run **only against the local app with fake seed data**.

## Architecture

![Architecture](design/architecture.png)

Every request goes through the same chain:
1. helmet security headers
2. rate and size limits
3. a server-side session
4. a CSRF token check
5. zod allow-list validation
6. **one central authorization service** ([`authz.js`](app/src/authz.js))
7. prepared SQL statements
8. escaped output

| | Main controls |
|---|---|
| **SI1 · Inputs / outputs** | zod allow-lists (unknown fields dropped) · parameterized queries only · EJS escaping + CSP `script-src 'self'` · CSRF tokens on every POST · receipts checked by magic bytes, 2 MB, random names outside the web root · CSV formula neutralisation |
| **SI2 · Authentication** | Argon2id (19 MiB, t=2) · 10 attempts / IP / 15 min · lockout after 5 failures · identical responses (no account enumeration) · session ID regenerated at login, destroyed at logout · 30 min idle / 12 h absolute · single-use hashed reset tokens |
| **SI3 · Authorization & hardening** | Group-scoped roles, creator/organizer ownership, non-member = 404 · UUIDs · append-only audit log (DB triggers) · secret only in git-ignored `.env` · `npm audit` (0 vulnerabilities) · JSON security log without secrets · CI with read-only token |

More diagrams:
- [data-flow diagram with trust boundaries](design/dfd.png)
- [login sequence](design/seq-login.png)
- [authorization sequence](design/seq-authz.png)
- [CSRF sequence](design/seq-csrf.png)

## Run it locally

Requires **Node.js ≥ 24.7**. It uses the built-in `node:sqlite` and `crypto.argon2`, so there is no database server to install.

```bash
cd app
cp .env.example .env                  # then set SESSION_SECRET:
node -e "console.log(require('crypto').randomBytes(32).toString('hex'))"
npm ci
npm run seed                          # fake users: alice / bob / carol / dave @example.test
npm start                             # http://127.0.0.1:3000
```
All demo accounts use the password `demo-password-2026`. Emails are written to `app/data/outbox/` and are not sent.

```bash
npm test                # 144 tests, including a 70-case permission matrix
npm run test:coverage   # money.js must stay ≥ 90 % (it is 100 % lines)
npm run audit
```

## Deliverables

| | Document | Content |
|---|---|---|
| D2 | [Personas → SR-A](deliverables/D2_SplitSafe_Personas_SR-A.pdf) | 38 real user quotes, 3 personas, 44 requirements |
| D3 | [Attackers → SR-B / SR-C](deliverables/D3_SplitSafe_Attacker_SR-B_SR-C.pdf) | 2 attacker personas, 5 misuse cases, AI review (48 suggestions decided), 55 requirements |
| D4 | [STRIDE & traceability](deliverables/D4_SplitSafe_STRIDE_Traceability.pdf) | 10 assets, 20 threats, 57 requirements traced to 101 evidence items |
| D5 | [Security design](deliverables/D5_SplitSafe_Security_Design.pdf) | DFD, trust boundaries, mechanisms, permission matrix, key decisions |
| D6 | [Secure implementation](deliverables/D6_SplitSafe_Secure_Implementation_1.pdf) | Input inventory, 5 attack reports with screenshots and retest |
| D7 | [Authentication worksheet](deliverables/D7_SplitSafe_Authentication_Worksheet.pdf) | Method choice, self-audit, top 3 fixes |
| — | [Final presentation](deliverables/SplitSafe_Final_Presentation.pdf) ([pptx](deliverables/SplitSafe_Final_Presentation.pptx)) | The security journey in 14 slides |

Each document has a `.docx` version next to it and is generated from the official course templates by `tools/build_*.py`. The presentation is built by [`tools/deck/build_deck.js`](tools/deck/build_deck.js) (pptxgenjs: `cd tools/deck && npm ci && node build_deck.js`). The requirement data lives in [`research/`](research/).

## Repository layout

```
app/           the application (src/, views/, test/, scripts/)
design/        diagrams (Graphviz .dot and PlantUML .puml sources + PNG)
evidence/      test output, npm audit, D6 attack screenshots/logs, demo video and screenshots
deliverables/  D2–D7 and the presentation (.docx/.pdf/.pptx)
research/      requirement versions, personas, threats and evidence data
prompts/       the standardized AI-review prompt and the unedited AI response
tools/         scripts that fill the templates and build the documents
```

## Known limitations

- No multi-factor authentication. TOTP is the first planned improvement.
- HTTPS (Secure cookies, HSTS) is only active in production mode; the local setup is plain HTTP.
- No email verification, and email goes to a local outbox.
- A recorded payment counts before the recipient confirms it. This is a deliberate trade-off: the recipient is notified, can delete it, and it stays in the audit log.
- Not covered: backups, load tests, uptime monitoring, cross-browser testing.
