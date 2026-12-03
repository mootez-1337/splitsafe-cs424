"""Fill the authentication worksheet (D7) from the actual code -> deliverables/D7_SplitSafe_Authentication_Worksheet.docx/.pdf"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import docxkit as dk  # noqa: E402
from build_d4 import locate  # noqa: E402

TEMPLATE = os.path.join(ROOT, "templates", "auth-project-worksheet.docx")
OUT = os.path.join(ROOT, "deliverables", "D7_SplitSafe_Authentication_Worksheet.docx")
doc = dk.load(TEMPLATE)
T = doc.tables
A = "app/src/routes/auth.js"

dk.fill_kv(T[0], {
    "Name": "Mootez Benslimen",
    "Student number": "[TO FILL BY STUDENT]",
    "Project name": "SplitSafe – shared expense tracking and splitting",
    "Date": "3 December 2026",
})

LOGIN = locate(A, "r.post('/login'")
FORGOT = locate(A, "r.post('/forgot-password'")
methods = {
    "Basic authentication": ("☐", "Not used", ""),
    "API key": ("☐", "Not used (no API; no third-party API keys in V1)", ""),
    "Server-side session (cookie)": ("☑", f"POST /login ({LOGIN}); session middleware {locate('app/src/app.js', 'app.use(session({')}; store {locate('app/src/sessionStore.js', 'export class SqliteStore')}; cookie ss.sid", "express-session + own SQLite store (node:sqlite); passwords: Node crypto.argon2 (Argon2id)"),
    "JWT access token": ("☐", "Not used", ""),
    "Refresh token": ("☐", "Not used", ""),
    "OAuth 2.0": ("☐", "Not used", ""),
    "OpenID Connect": ("☐", "Not used", ""),
    "SSO with SAML": ("☐", "Not used", ""),
    "Multi-factor": ("☐", "Not used (planned improvement, section 5)", ""),
    "Other": ("☑", f"Other: single-use email tokens for password reset ({FORGOT}) and group invitations; not a login method on their own", "Node crypto.randomBytes + SHA-256"),
    "None": ("☐", "", ""),
}
for row in T[1].rows[1:]:
    key = row.cells[0].text.strip()
    for k, (tick, where, lib) in methods.items():
        if key.startswith(k):
            if k == "Other":
                dk.set_cell(row.cells[0], "Other: email tokens (password reset, invitations)")
                where = where.replace("Other: ", "")
            dk.set_cell(row.cells[1], tick)
            dk.set_cell(row.cells[2], where)
            dk.set_cell(row.cells[3], lib)
dk.shrink_table(T[1], 9)
dk.set_col_widths(T[1], [1.6, 0.6, 2.6, 1.7])

dk.set_cell(T[2].rows[0].cells[0], "Group members and organizers log in from a web browser (phone or laptop) with email and password. "
            "The accounts live in SplitSafe's own SQLite database (users table); there is no external identity provider.")
dk.set_cell(T[3].rows[0].cells[0], "SplitSafe is one server-rendered website on one server, so a session cookie is the simplest fit: Express "
            "supports it directly, and the server can end a session at any time, which FR-02 (logout), FR-20 (reset ends sessions) "
            "and FR-27 (password change) require. The cookie is HttpOnly, so injected script cannot read it.")
dk.set_cell(T[4].rows[0].cells[0], "JWT access tokens: rejected because a stolen JWT stays valid until it expires (logout cannot cancel it "
            "without a deny-list, i.e. server state again) and storing it in localStorage exposes it to XSS. "
            "'Sign in with Google' (OIDC): rejected for V1 because it adds a third party and some users (P2's friends) may not "
            "have or want a Google account; it could be added later as an option.")
dk.set_cell(T[5].rows[0].cells[0], "The server must store every session (sessions table) and look it up on each request, which makes "
            "scaling to several servers harder (they must share the store). Cookies are sent automatically by the browser, so "
            "CSRF protection is mandatory (synchronizer token, NFR-23). Password login alone, without MFA, is still exposed to "
            "phishing and to credential stuffing that gets past the rate limits.")

dk.fill_kv(T[6], {
    "Where are passwords stored": f"users.password_hash in data/splitsafe.db, as Argon2id (19 MiB, 2 passes, parallelism 1, 16-byte random salt) in PHC format: {locate('app/src/security.js', 'const PARAMS = { memory: 19456')}. Plain passwords are never stored or logged.",
    "Where do tokens or session IDs live": "Session ID only in the ss.sid cookie (HttpOnly, SameSite=Lax, Secure in production, signed with SESSION_SECRET). Nothing in localStorage. Reset and invitation tokens travel only in email links; the database keeps their SHA-256 hash.",
    "How long does a token or session last": "Session: 30 minutes of inactivity (rolling) and at most 12 hours in total. Reset token: 30 minutes, single use. Invitation: 7 days, 10 uses (link) or 1 (email).",
    "What happens at logout": f"Server forgets it too: POST /logout calls req.session.destroy(), which deletes the row in the sessions table, and clears the cookie ({locate(A, 'req.session.destroy((err)')}). A password reset or change also deletes the user's other sessions ({locate('app/src/sessionStore.js', 'destroyUserSessions(userId')}).",
    "Where are secrets kept": "SESSION_SECRET in app/.env, which is git-ignored; only app/.env.example with a placeholder is committed. The app refuses to start without a 256-bit secret (src/config.js). Checked: git ls-files and git log -p show no secret (evidence/tests/d7-self-audit.txt).",
    "Is everything served over HTTPS": "Not locally: the course version runs on http://127.0.0.1:3000. In production mode the app expects a TLS reverse proxy, sets Secure cookies and sends HSTS (1 year); this is configured and tested in production mode but not deployed, so HTTPS is a remaining gap of the local setup.",
})
dk.shrink_table(T[6], 9)

audit = [
    ("No", "git ls-files shows only app/.env.example; git log -p | grep for SESSION_SECRET values, api_key and hard-coded passwords: no match except the fake demo/test passwords (evidence/tests/d7-self-audit.txt)."),
    ("No", f"IDs come from express-session's uid-safe (24 random bytes). req.session.regenerate() at login ({locate(A, 'req.session.regenerate')}); test 'regenerates the session ID at login' compares the cookie before and after."),
    ("No", "destroy() deletes the server-side row; the same test checks the sessions table is empty after logout and the old cookie is redirected to /login."),
    ("No (N/A)", "No JWT is used anywhere (grep -ri jwt app/src returns nothing)."),
    ("No (N/A)", "No refresh tokens. The closest are reset tokens, which are single-use (used_at set) and expire after 30 minutes (test: reuse gives 400)."),
    ("No (N/A)", "No OAuth. The only redirect after login is returnTo, restricted to relative paths by safeReturnTo() (src/security.js)."),
]
for row, (yn, note) in zip(T[7].rows[1:], audit):
    dk.set_cell(row.cells[1], yn)
    dk.set_cell(row.cells[2], note)
dk.shrink_table(T[7], 9)

dk.fill_rows(T[8], [
    ["1", "Add optional TOTP multi-factor authentication (with recovery codes) for all users, required for organizers.", "Stops credential stuffing (AP1, T-01) even when the password was reused elsewhere; OWASP names MFA the primary countermeasure (D3 F3)."],
    ["2", "Deploy behind HTTPS (TLS reverse proxy) and run with NODE_ENV=production.", "Today the cookie and password travel in clear on the local HTTP setup; production mode turns on Secure cookies and HSTS (NFR-08)."],
    ["3", "Verify email addresses at registration (rejected AI-02) and check new passwords against a large breached-password list (e.g. k-anonymity range API).", "Stops sign-ups with someone else's email intercepting invitations, and blocks passwords already in breach lists, which the 120-entry list misses."],
])
dk.shrink_table(T[8], 9)
dk.set_cell(T[9].rows[0].cells[0], "If I started this project again, I would use server-side sessions again, with TOTP MFA from the first "
            "version, because sessions fit a single server-rendered site and can be revoked immediately, and MFA is the one control "
            "that really stops credential stuffing.")

doc.save(OUT)
print("saved", OUT)
print("pdf", dk.to_pdf(OUT))
