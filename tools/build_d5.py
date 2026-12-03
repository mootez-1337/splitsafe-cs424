"""Fill the official D5 template -> deliverables/D5_SplitSafe_Security_Design.docx/.pdf"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import docxkit as dk  # noqa: E402
from docx.shared import Inches  # noqa: E402

TEMPLATE = os.path.join(ROOT, "templates", "CS424 – Deliverable 5 Security Design Document.docx")
OUT = os.path.join(ROOT, "deliverables", "D5_SplitSafe_Security_Design.docx")
doc = dk.load(TEMPLATE)
T = doc.tables

dk.fill_kv(T[0], {
    "Student Name": "Mootez Benslimen",
    "Project Title": "SplitSafe – Shared Expense Tracking and Splitting Web Application",
    "Tech Stack": "Frontend: server-rendered EJS templates + CSS, no client-side JavaScript. Backend: Node.js 24+ / Express 5 "
        "(helmet, express-session, express-rate-limit, multer, zod, pino). Database: SQLite through Node's built-in node:sqlite "
        "(prepared statements). Password hashing: Node's built-in crypto.argon2 (Argon2id).",
    "Hosting / Deployment Target": "Course version: local only, http://127.0.0.1:3000 with fake seed data. Intended deployment: one "
        "Linux server behind a TLS-terminating reverse proxy (HTTPS only), NODE_ENV=production, mail through a transactional "
        "email provider.",
    "Repository Link": "https://github.com/mootez-1337/splitsafe-cs424 (private; app in app/, diagrams in design/, evidence in evidence/)",
})

# ---- 1. DFD image in the diagram cell
cell = T[1].rows[1].cells[0]
dk.set_cell(cell, "Level-1 DFD (source: design/dfd.dot, rendered with Graphviz to design/dfd.png). Dashed boxes are trust zones; "
            "<T-xx> marks where each D4 threat sits; TB-xx labels mark boundary-crossing flows.")
cell.add_paragraph().add_run().add_picture(os.path.join(ROOT, "design", "dfd.png"), width=Inches(6.2))

dk.fill_rows(T[2], [
    ["TB-01", "User's browser → SplitSafe server (internet)", "Email, password, session cookie, form data with CSRF token, receipt files, invitation and reset tokens in URLs",
     "T-01, T-02, T-03, T-05, T-11, T-15, T-16, T-17",
     "Argon2id + login throttling/lockout (2.1); server-side sessions, HttpOnly/SameSite cookies, timeouts (2.2); zod validation, output encoding, CSP, CSRF tokens, upload checks, rate and size limits (2.4); HTTPS + HSTS when deployed"],
    ["TB-02", "Server processes → data stores (SQLite DB, receipt files, audit log)", "SQL queries, password hashes, token hashes, sessions, receipt files, audit entries",
     "T-06, T-07, T-08, T-12",
     "Prepared statements only (2.4); append-only audit triggers; files stored outside the web root under random names; DB file mode 600 (2.5)"],
    ["TB-03", "Server → email delivery (third party)", "Recipient address, reset and invitation links",
     "T-03, T-19",
     "Links built from configured BASE_URL; tokens single-use/limited, expiring, stored only as hashes; no other data in emails (2.1, 2.3)"],
    ["TB-04", "Privilege: member → another group's or another member's data", "Group, expense, settlement, invitation and user IDs in URLs and forms",
     "T-04, T-10, T-12",
     "Central authorization service: membership check for every ID, creator/organizer check for changes, same 404 for non-members, random UUIDs (2.3)"],
    ["TB-05", "Privilege: member → organizer functions (invite, revoke, remove member)", "Invitation requests, member IDs",
     "T-18, T-19",
     "authz.organizer() on each organizer route; role never read from the request; allow-list schemas (2.3, 2.4)"],
    ["TB-06", "Operator / configuration → server (secrets, dependencies)", "Session secret from .env, npm packages",
     "T-13, T-14, T-20",
     ".env git-ignored, start refused without 256-bit secret (2.5); logger never receives secrets (2.6); lock file + npm audit in CI"],
])
dk.shrink_table(T[2], 8)

# ---- 2. mechanisms
dk.fill_rows(T[3], [
    ["Password hashing", "Argon2id via Node crypto.argon2: 19 MiB, 2 passes, parallelism 1, 16-byte random salt, 32-byte tag, PHC string", "src/security.js (hashPassword/verifyPassword), used by auth routes", "NFR-07, FR-01", "Stored hashes start with $argon2id$v=19$m=19456,t=2,p=1$ (test 'stores Argon2id hashes')"],
    ["Login throttling / lockout", "10 attempts per IP per 15 min on login, register, reset, invite-accept (express-rate-limit); account locked 15 min after 5 consecutive failures, owner emailed, reset clears it; same generic error; dummy hash check for unknown emails", "src/app.js (authLimiter), src/routes/auth.js (POST /login)", "NFR-20, FR-01", "4th attempt with limit 3 gets 429; 6th login after 5 failures refused even with right password (tests)"],
    ["Password reset", "32-byte random token, SHA-256 stored, 30 min, single use, 3 mails/hour/address, same response for unknown email, link from BASE_URL, all sessions ended and lockout cleared on success", "src/routes/auth.js (/forgot-password, /reset-password/:token)", "FR-20", "Test 'password reset: same answer…': token not in DB in clear, reuse gives 400, old session logged out"],
    ["MFA (yes / no)", "No. Accepted residual risk for V1: AP1 is slowed by throttling, lockout and the common-password list. MFA (TOTP) is the first planned improvement (D7).", "N/A", "Design only", "N/A"],
])
dk.fill_rows(T[4], [
    ["Server-side sessions or JWT", "Server-side sessions (express-session) stored in the SQLite sessions table; opaque random ID in the cookie; no JWT", "src/app.js, src/sessionStore.js", "FR-02", "Session row exists per login and disappears at logout (test)"],
    ["Cookie flags", "Name ss.sid; HttpOnly; SameSite=Lax; Secure when NODE_ENV=production (HTTPS); signed with SESSION_SECRET (≥256 bits)", "src/app.js session() options", "FR-02, NFR-08", "Set-Cookie inspected in tests; Secure present in production-mode test"],
    ["Idle and absolute timeout", "Idle 30 min (rolling cookie maxAge, store expiry); absolute 12 h (createdAt checked on every request)", "src/app.js", "FR-02", "Session with createdAt older than 12 h is destroyed and redirected to /login"],
    ["Logout", "POST /logout (CSRF-protected) destroys the server session and clears the cookie; password reset/change also delete the user's other sessions", "src/routes/auth.js, src/sessionStore.js destroyUserSessions()", "FR-02, FR-20, FR-27", "After logout the old cookie is redirected to /login (test)"],
])
dk.fill_rows(T[5], [
    ["Model (roles, ownership)", "Group-scoped roles: member and organizer (one per group, the creator); ownership: expense creator, settlement recorder/recipient. No global admin (not needed: no cross-group function).", "memberships table; src/authz.js", "FR-09, FR-10, FR-15, FR-22, NFR-09", "Permission matrix (section 3) = 70 automated tests"],
    ["Where checks run", "On the server only, in one central authorization service called by every route that receives an ID; the templates only hide buttons", "src/authz.js", "FR-17, NFR-09", "Hidden buttons are not relied on: tests send the requests directly"],
    ["Deny by default", "authz.member() throws NotFound unless an active membership row exists; any exception goes to the error handler (fail closed); unknown routes 404", "src/authz.js, src/app.js error handler", "FR-17", "Outsider gets 404 on every group route (matrix tests)"],
    ["Ownership checks (IDOR)", "Every expense/settlement/invitation ID is loaded, then its group membership and ownership are checked; IDs are random v4 UUIDs; non-member answer identical to non-existent", "src/authz.js expense(), expenseForChange(), settlementForDelete()", "FR-17, FR-09, FR-10, FR-22, NFR-22", "Member editing someone else's expense → 403; outsider → 404 (matrix tests); D6 URL tampering screenshot"],
    ["Other (your app)", "Invitations: random 32-byte token (hash stored), 7-day expiry, 10 uses (link) / 1 use and matching email (email invitation), revocable, 50-member cap; balance-zero rule for leave/remove", "src/routes/groups.js invitation and membership routes", "FR-04, FR-05, FR-15, FR-16", "Invitation tests (expired, guessed, wrong email)"],
])
dk.fill_rows(T[6], [
    ["Server-side validation", "zod schema per route; explicit allow-list (unknown keys stripped); amounts parsed to integer cents (≤1,000,000.00, 2 decimals); lengths, dates, UUIDs checked; payer/participants must be members", "src/validation.js, used in src/routes/*.js", "FR-21, FR-22, NFR-27", "Invalid inputs return 400 (9 cases in tests); D6 route inventory"],
    ["Database queries", "node:sqlite prepared statements with bound parameters only; no string-built SQL", "src/db/index.js, src/repo.js, routes", "NFR-26", "D6 SQL-injection report; grep shows no template literals in SQL"],
    ["Output encoding", "EJS <%= %> (HTML-escaped) for all user data; <%- only for includes; CSP default-src 'self', script-src 'self', no inline scripts; Referrer-Policy no-referrer", "views/*.ejs, src/app.js helmet", "NFR-25", "D6 stored-XSS report: payload shown as text, 0 alerts"],
    ["CSRF protection", "Synchronizer token in the session, hidden _csrf field in every form, checked on every POST (after multer for multipart), constant-time compare; no state change on GET; SameSite=Lax as second layer", "src/security.js csrfMiddleware/csrfCheck", "NFR-23", "POST without token → 403; D6 attacker page on another port → 403"],
    ["File uploads", "Receipts: multer in memory, 1 file, 2 MB; type from magic bytes (PNG/JPEG only); stored in data/uploads (outside public/) as <uuid>.png|jpg, mode 600; served only to group members with nosniff and fixed Content-Type", "src/routes/groups.js (receiptUpload, saveReceipt, GET /expenses/:id/receipt)", "FR-28, NFR-24", "D6 upload report (HTML/SVG/3 MB rejected, ../ name ignored); matrix row 'View receipt'"],
    ["Other (your app)", "CSV export: cells starting with = + - @ tab CR prefixed with '; money is integer cents with largest-remainder split; optimistic version check on edits", "src/security.js csvCell, src/money.js, src/routes/groups.js", "FR-24, NFR-16, NFR-05", "CSV and 409-conflict tests; money unit tests"],
])
dk.fill_rows(T[7], [
    ["Where secrets are stored", "SESSION_SECRET in app/.env (git-ignored); only .env.example with a placeholder is committed; app refuses to start if the secret is shorter than 64 hex chars; no other secrets in V1", "src/config.js, .gitignore", "NFR-30, FR-02", "git ls-files shows no .env; git log -p has no secret value (D7 self-audit)"],
    ["Database account privileges", "SQLite has no database users: the database file is created with mode 600 so only the application's OS account can read or write it; the app runs as an unprivileged user and listens on 127.0.0.1", "src/db/index.js (chmodSync), src/server.js", "NFR-14", "ls -l data/splitsafe.db shows -rw-------"],
])
dk.fill_rows(T[8], [
    ["Security events logged", "JSON lines (pino): login success/failure, lockout, rate limiting, registration with existing email, reset requested/done/throttled, password change, access denied (with object type and ID), CSRF rejection, invitation accepted, member removed, data export; each with time, user ID, IP", "src/logger.js secEvent(), called from routes and authz", "NFR-21", "Test 'access denials are logged'; server output during the D6 run"],
    ["Data never logged", "Passwords, reset and invitation tokens, session IDs and cookies: never passed to the logger; redact list as a safety net; emails go to the outbox, not the log", "src/logger.js, src/mailer.js", "NFR-21", "Search of the log output for the demo password and tokens returns nothing"],
    ["Error messages to users", "Generic 404/403/500 pages; stack traces only in the server log; x-powered-by disabled; login errors identical for unknown email and wrong password", "src/app.js error handler", "NFR-28, NFR-20", "Test 'errors show a generic page'"],
])
for i in range(3, 9):
    dk.shrink_table(T[i], 8)
    dk.set_col_widths(T[i], [0.95, 2.1, 1.25, 0.8, 1.4])

# ---- 3. permission matrix
hdr = T[9].rows[0].cells
for c, v in zip(hdr, ["Action", "Anonymous", "Member (of this group)", "Organizer (of this group)", "Admin", "Req. ID"]):
    dk.set_cell(c, v)
NA = "— (no global admin)"
dk.fill_rows(T[9], [
    ["Register / log in / reset password", "Allow", "—", "—", NA, "FR-01, FR-02, FR-20"],
    ["Log out / change own password", "Deny", "Own only", "Own only", NA, "FR-02, FR-27"],
    ["View own dashboard (personal summary)", "Deny", "Own only", "Own only", NA, "FR-14"],
    ["Create a group", "Deny", "Allow (becomes its organizer)", "Allow", NA, "FR-03"],
    ["View group page (expenses, balances, members)", "Deny", "Allow", "Allow", NA, "FR-12, FR-13, FR-17"],
    ["Add expense", "Deny", "Allow", "Allow", NA, "FR-07, FR-21"],
    ["Edit expense", "Deny", "Own only (creator)", "Allow", NA, "FR-09"],
    ["Delete expense", "Deny", "Own only (creator)", "Allow", NA, "FR-10"],
    ["View receipt of an expense", "Deny", "Allow", "Allow", NA, "FR-28"],
    ["Record settlement payment", "Deny", "Own only (as payer or recipient)", "Own only (as payer or recipient)", NA, "FR-22"],
    ["Delete settlement payment", "Deny", "Own only (recorder or recipient)", "Allow", NA, "FR-22"],
    ["Create / revoke invitation", "Deny", "Deny", "Allow", NA, "FR-04"],
    ["Open invitation link", "Allow (prompted to log in)", "Allow", "Allow", NA, "FR-06"],
    ["Accept invitation", "Deny", "Allow (valid token; email must match for email invitations)", "—", NA, "FR-05"],
    ["Remove a member (zero balance)", "Deny", "Deny", "Allow", NA, "FR-15"],
    ["Leave group (zero balance)", "Deny", "Own only", "Own only (only if last member)", NA, "FR-16"],
    ["View audit trail", "Deny", "Allow", "Allow", NA, "FR-19"],
    ["Export group CSV", "Deny", "Allow", "Allow", NA, "FR-24"],
    ["View balance breakdown", "Deny", "Own only", "Own only", NA, "FR-26"],
    ["View notifications", "Deny", "Own only", "Own only", NA, "FR-18"],
    ["Any action on a group the user is not in", "Deny", "Deny (404)", "Deny (404)", NA, "FR-17"],
])
dk.shrink_table(T[9], 8)
dk.insert_paragraph_after(next(x for x in doc.paragraphs if x.text.startswith("Instruction. One row per real action")),
    "Roles are per group: a user is a member in one group and may be the organizer of another. The 14 actions marked in "
    "app/test/permissions.test.js are tested for all five cases (anonymous, outsider, member, creator, organizer): 70 tests, all passing.")

# ---- 4. key decisions
rows = {
    "Decision": ["One central authorization service (src/authz.js) that every route calls with the ID it received; it returns the same 404 for 'not a member' and 'does not exist', and throws (deny) on any error.",
                 "Server-side sessions in SQLite with an opaque cookie (HttpOnly, SameSite=Lax) plus a synchronizer CSRF token, instead of a JWT kept in the browser."],
    "Alternatives": ["A membership check written in each route; database row-level security (not available in SQLite).",
                     "JWT access token in localStorage or a cookie; the default in-memory session store."],
    "Why": ["One place to read and test; a new route cannot forget the check because it only gets data through authz. Cost: every request does one extra indexed lookup.",
            "Logout and password reset can really end a session on the server (FR-02, FR-20); no token readable by injected script; simple for a single server. Cost: server keeps state and every form needs a token."],
    "Threat": ["T-10 and T-04: AP2, the curious/greedy member who changes group and expense IDs (MS-02, MS-03), as in the SplitPro IDOR (D3 F9). Riskiest boundary: TB-04.",
               "T-02, T-05 and T-15: AP1 reusing a stolen session after takeover (MS-01) and cross-site requests against logged-in members; boundary TB-01."],
}
for r in T[10].rows[1:]:
    key = r.cells[0].text.strip()
    for k, v in rows.items():
        if key.startswith(k):
            dk.set_cell(r.cells[1], v[0]); dk.set_cell(r.cells[2], v[1])
dk.shrink_table(T[10], 9)

# ---- 5. peer review: must be real
dk.fill_kv(T[11], {"Reviewer Name": "[TO FILL BY STUDENT: classmate's name after the real peer review]"})
dk.fill_rows(T[12], [
    ["PR-01", "[to fill]", "[TO FILL BY STUDENT: real finding from the classmate's review; not invented]", "[to fill]", "[to fill]"],
    ["PR-02 (if any)", "[to fill]", "[to fill]", "[to fill]", "[to fill]"],
])

# ---- 6. ASVS (optional)
dk.fill_rows(T[13], [["—", "—", "Optional section not completed."]])

dk.set_col_widths(T[0], [1.8, 4.7])
dk.set_col_widths(T[2], [0.55, 1.3, 1.5, 0.9, 2.25])
dk.set_col_widths(T[9], [1.7, 0.9, 1.25, 1.25, 0.7, 0.7])
doc.save(OUT)
print("saved", OUT)
print("pdf", dk.to_pdf(OUT))
