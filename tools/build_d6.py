"""Fill the official D6 template from the real attack runs -> deliverables/D6_SplitSafe_Secure_Implementation_1.docx/.pdf"""
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import docxkit as dk  # noqa: E402
from docx.shared import Inches  # noqa: E402
from build_d4 import locate  # noqa: E402  (same file:line resolver; also rebuilds D4)

TEMPLATE = os.path.join(ROOT, "templates", "CS424_D6_Student_Template (1).docx")
OUT = os.path.join(ROOT, "deliverables", "D6_SplitSafe_Secure_Implementation_1.docx")
EV = os.path.join(ROOT, "evidence", "d6")
run1 = {(e["attack"], e["step"]): e for e in json.load(open(os.path.join(EV, "run1-log.json")))}
run2 = {(e["attack"], e["step"]): e for e in json.load(open(os.path.join(EV, "run2-log.json")))}
git = lambda *a: subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True).stdout.strip()  # noqa: E731
BUILD_COMMIT = git("log", "--format=%h", "--grep=Build SplitSafe app", "-1")
SCRIPT_COMMIT = git("log", "--format=%h", "--grep=D6: browser-driven attack script", "-1")
RETEST_COMMIT = git("log", "--format=%h", "--grep=D6: retest run", "-1")

doc = dk.load(TEMPLATE)
T = doc.tables
due = next(p for p in doc.paragraphs if "Due:" in p.text)
for r in due.runs:
    r.text = r.text.replace("______________", "see Moodle")
dk.fill_kv(T[0], {
    "Student name": "Mootez Benslimen",
    "Project title": "SplitSafe – Shared Expense Tracking and Splitting Web Application",
    "Repository link": "[TO FILL BY STUDENT: GitHub URL once pushed] (local repository; app in app/)",
    "Commit submitted": f"{SCRIPT_COMMIT} (application + attack script, tested in run 1); retest evidence in {RETEST_COMMIT}",
})

V = "app/src/validation.js"
uuid_note = "URL IDs: looked up with a bound parameter through src/authz.js; anything that is not an ID the user may access → 404"
routes = [
    ("POST /register", "email, displayName, password", f"{locate(V, 'register: z.object')} (schemas.register) + common-password list"),
    ("POST /login", "email, password", f"{locate(V, 'login: z.object')} (schemas.login)"),
    ("POST /logout", "_csrf only", f"{locate('app/src/security.js', 'export function csrfCheck')} (CSRF token check; no other input)"),
    ("POST /forgot-password", "email", f"{locate(V, 'forgot: z.object')} (schemas.forgot)"),
    ("GET, POST /reset-password/:token", "token (URL), password", f"token: length check + hash lookup {locate('app/src/routes/auth.js', 'function validReset')}; password: {locate(V, 'reset: z.object')}"),
    ("POST /account/password", "currentPassword, newPassword", f"{locate(V, 'changePassword: z.object')} (schemas.changePassword)"),
    ("POST /groups", "name", f"{locate(V, 'group: z.object')} (schemas.group)"),
    ("GET /groups/:gid, /groups/:gid/audit, /export.csv, /breakdown, /expenses/new", "gid (URL)", f"{uuid_note}: {locate('app/src/authz.js', 'member(req, gid)')}"),
    ("POST /groups/:gid/expenses (multipart)", "gid (URL), description, amount, payerId, participants[], date, receipt (file)", f"{locate(V, 'expense: z.object')} + membership check {locate('app/src/routes/groups.js', 'function validateExpense')}; file: {locate('app/src/routes/groups.js', 'function saveReceipt')}"),
    ("GET /expenses/:eid/edit, GET /expenses/:eid/receipt", "eid (URL)", f"{uuid_note}: {locate('app/src/authz.js', 'expense(req, eid)')}"),
    ("POST /expenses/:eid (multipart)", "eid (URL), same fields as add + version, receipt (file)", f"{locate(V, 'expense: z.object')} + {locate(V, 'expenseVersion: z.object')}"),
    ("POST /expenses/:eid/delete", "eid (URL), version", f"{locate(V, 'expenseVersion: z.object')} + {locate('app/src/authz.js', 'expenseForChange(req, eid)')}"),
    ("POST /groups/:gid/settlements", "gid (URL), direction, otherUserId, amount", f"{locate(V, 'settlement: z.object')} + member/self checks in the route"),
    ("POST /settlements/:sid/delete", "sid (URL)", f"{uuid_note}: {locate('app/src/authz.js', 'settlementForDelete(req, sid)')}"),
    ("POST /groups/:gid/invitations", "gid (URL), kind, email", f"{locate(V, 'invitation: z.object')} (schemas.invitation)"),
    ("POST /groups/:gid/invitations/:iid/revoke", "gid, iid (URL)", "organizer check + lookup with both IDs bound (src/routes/groups.js)"),
    ("GET, POST /invite/:token", "token (URL)", f"length check + hash lookup {locate('app/src/routes/groups.js', 'function findInvitation')}"),
    ("POST /groups/:gid/members/:uid/remove", "gid, uid (URL)", "organizer check + membership lookup with bound IDs (src/routes/groups.js)"),
    ("POST /groups/:gid/leave", "gid (URL)", f"{uuid_note}"),
    ("POST /notifications/read", "_csrf only", "no input besides the CSRF token; acts on the session user only"),
]
dk.fill_rows(T[1], [[m, f, "Yes", w] for m, f, w in routes])
dk.shrink_table(T[1], 8)
dk.set_col_widths(T[1], [1.7, 1.6, 0.6, 2.6])


def report(table, rows, shots):
    dk.fill_kv(table, rows)
    dk.shrink_table(table, 9)
    dk.set_col_widths(table, [1.6, 4.9])
    anchor = table
    for s in shots:
        p = doc.add_paragraph()
        p.add_run().add_picture(os.path.join(EV, s), width=Inches(6.0))
        cap = doc.add_paragraph(f"Screenshot: evidence/d6/{s}")
        anchor_el = anchor._tbl if hasattr(anchor, "_tbl") else anchor._p
        anchor_el.addnext(p._p)
        p._p.addnext(cap._p)
        anchor = cap


SAFE = f"Protection present since the application was built (commit {BUILD_COMMIT}); no code change was needed."
r1, r2 = run1, run2
report(T[2], {
    "What I tried": "(1) POST /login with email ' OR '1'='1' -- and password ' OR '1'='1. (2) As Alice, add expense with description x'); DROP TABLE expenses; -- . (3) GET /groups/1' OR '1'='1 (URL-encoded) as Alice. Driven in Chromium by app/scripts/d6-attacks.mjs against http://127.0.0.1:3000 (fake seed data).",
    "What happened": f"(1) HTTP {r1[('sqli','login bypass attempt')]['status']}, generic 'Invalid email or password.' (run1-2.1-sqli-login.png). (2) Expense saved and shown as plain text; expenses table {r1[('sqli','payload in expense description')]['before']} → {r1[('sqli','payload in expense description')]['after']} rows, nothing dropped (run1-2.1-sqli-expense.png). (3) HTTP {r1[('sqli','payload in URL id')]['status']} generic not-found page (run1-2.1-sqli-url.png).",
    "What was exploited": f"Already safe because every query is a node:sqlite prepared statement with bound parameters ({locate('app/src/db/index.js', 'Every query uses bound parameters')}); login looks the user up with ? ({locate('app/src/repo.js', 'userByEmail')}); the expense insert binds every value ({locate('app/src/routes/groups.js', 'INSERT INTO expenses (id, group_id, description')}); URL IDs only reach SELECT ... WHERE id = ? ({locate('app/src/authz.js', 'WHERE m.group_id = ? AND m.user_id = ?')}).",
    "How I secured it": SAFE + " Automated regression tests: app/test/security.test.js 'SQL injection payload in login…' and '…in an expense description…'.",
    "Retest": f"Same three inputs re-run on a fresh database (run 2, evidence commit {RETEST_COMMIT}): login {r2[('sqli','login bypass attempt')]['status']}, description stored literally ({r2[('sqli','payload in expense description')]['storedLiterally']}), URL {r2[('sqli','payload in URL id')]['status']}. Screenshots run2-2.1-*.png.",
}, ["run1-2.1-sqli-login.png", "run1-2.1-sqli-expense.png"])

m1 = r1[("mass", "extra fields on add expense")]
m2 = r2[("mass", "extra fields on add expense")]
report(T[3], {
    "What I tried": "Logged in as Carol (ordinary member of Flat 12B). Opened Add expense, added hidden inputs with dev tools: created_by=<Alice's id>, createdBy=<Alice's id>, group_id=<Dave's private group>, groupId=<same>, amount_cents=1, version=99, role=organizer; amount field 25.00. Second try: Create group with extra organizer_id=<Alice's id>.",
    "What happened": f"Expense created, but stored with creator = Carol ({m1['createdByIsCarol']}), group = Flat 12B ({m1['groupIsFlat']}), amount_cents = {m1['amount_cents']}, version = {m1['version']}; Carol's role still '{m1['carolRole']}'. New group's organizer = Carol ({r1[('mass','organizer_id on create group')]['organizerIsCarol']}). Screenshot run1-2.2-mass-assignment.png.",
    "What was exploited": f"Already safe because each route parses the body with a zod object that keeps only listed keys ({locate(V, 'unknown fields (e.g. createdBy')}, schema {locate(V, 'expense: z.object')}); creator and group come from the session and URL ({locate('app/src/routes/groups.js', '.run(eid, gid, data.description, data.amount')}); req.body is never passed to the database.",
    "How I secured it": SAFE + " Regression test: 'mass assignment: extra fields (createdBy, groupId, amount_cents) are ignored'.",
    "Retest": f"Same request in run 2: creator Carol = {m2['createdByIsCarol']}, group Flat 12B = {m2['groupIsFlat']}, amount_cents = {m2['amount_cents']}, role = {m2['carolRole']} (run2-2.2-mass-assignment.png).",
}, ["run1-2.2-mass-assignment.png"])

x1 = r1[("xss", "stored payload viewed by another member")]
x2 = r2[("xss", "stored payload viewed by another member")]
report(T[4], {
    "What I tried": "As Alice, added an expense in Flat 12B with description <script>alert(document.cookie)</script><img src=x onerror=\"alert(1)\">. Then logged in as Bob (victim, same group) and opened the group page, counting JavaScript dialogs.",
    "What happened": f"No script ran: {x1['dialogs']} alert dialogs. The HTML contains the escaped form &lt;script&gt;… ({x1['escapedInHtml']}) and not the raw tag ({not x1['rawScriptInHtml']}); the payload is displayed as text. CSP header: {x1['csp']}. Screenshot run1-2.3-xss.png.",
    "What was exploited": f"Already safe because the template prints the description with the escaping EJS tag <%= %> ({locate('app/views/group.ejs', '<td><%= e.description %>')}); no user data is printed with <%- ; and helmet sends a CSP without 'unsafe-inline' ({locate('app/src/app.js', 'contentSecurityPolicy')}) as a second layer.",
    "How I secured it": SAFE + " Regression test: 'stored XSS in a description is HTML-escaped on output'.",
    "Retest": f"Same payload in run 2: {x2['dialogs']} dialogs, escaped = {x2['escapedInHtml']} (run2-2.3-xss.png).",
}, ["run1-2.3-xss.png"])

u = lambda r, k: r[("upload", k)]  # noqa: E731
report(T[5], {
    "What I tried": "As Alice, Add expense with multipart uploads sent from the page (fetch + FormData): (a) receipt.png that is really HTML with <script>; (b) receipt.svg with an onload script; (c) a real PNG named ../../public/evil.png (path traversal); (d) a 3 MB PNG.",
    "What happened": f"(a) HTTP {u(r1,'htmlAsPng')['status']}, (b) HTTP {u(r1,'svgScript')['status']}, (d) HTTP {u(r1,'tooBig')['status']}: rejected, nothing stored. (c) accepted (it is a valid PNG, HTTP {u(r1,'traversalName')['status']} redirect) but stored as {u(r1,'stored name for traversal attempt')['storedAs']} in data/uploads; public/evil.png exists: {u(r1,'stored name for traversal attempt')['publicEvilExists']}. Screenshot run1-2.4-upload.png.",
    "What was exploited": f"Already safe because the type is decided from the file's magic bytes, not the name or Content-Type ({locate('app/src/routes/groups.js', 'export function sniffImage')}); multer limits the size to 2 MB and keeps the file in memory until it passes ({locate('app/src/routes/groups.js', 'const upload = multer')}); the stored name is a server-generated UUID ({locate('app/src/routes/groups.js', 'const name = `${repo.uuid()}.${kind.ext}`')}) in data/uploads outside public/; download is member-only with a fixed Content-Type and nosniff ({locate('app/src/routes/groups.js', "r.get('/expenses/:eid/receipt'")}).",
    "How I secured it": SAFE + " Regression tests: 'rejects HTML disguised as an image (magic bytes)', 'rejects files over 2 MB', 'accepts a real PNG and serves it only to members'.",
    "Retest": f"Run 2, same four files: (a) {u(r2,'htmlAsPng')['status']}, (b) {u(r2,'svgScript')['status']}, (d) {u(r2,'tooBig')['status']}; (c) stored as {u(r2,'stored name for traversal attempt')['storedAs']}, public/evil.png exists: {u(r2,'stored name for traversal attempt')['publicEvilExists']} (run2-2.4-upload.png).",
}, ["run1-2.4-upload.png"])

c1 = r1[("csrf", "cross-origin auto-submitting form")]
c2 = r2[("csrf", "cross-origin auto-submitting form")]
report(T[6], {
    "What I tried": "Alice logged in to SplitSafe at http://127.0.0.1:3000. In the same browser she opened an attacker page served on http://127.0.0.1:4000 ('Win a free trip!') whose script auto-submits <form method=POST action=http://127.0.0.1:3000/expenses/<Rent November id>/delete> with version=1 and no CSRF token. Same host, different port = same site, so SameSite=Lax still sends the cookie: only the token can stop it.",
    "What happened": f"HTTP {c1['status']} 'Request blocked' page; the expense still exists ({c1['expenseStillExists']}). Screenshot run1-2.5-csrf.png.",
    "What was exploited": f"Already safe because every POST must carry the per-session synchronizer token, compared in constant time ({locate('app/src/security.js', 'export function csrfValid')}); the check runs for all urlencoded POSTs ({locate('app/src/app.js', 'app.use(csrfMiddleware)')}) and after multer on upload routes ({locate('app/src/routes/groups.js', "r.post('/groups/:gid/expenses', requireAuth, receiptUpload, csrfCheck")}); no GET route changes state.",
    "How I secured it": SAFE + " Regression tests: 'rejects a state-changing POST without a token' and 'rejects a multipart POST with a wrong token'.",
    "Retest": f"Run 2, same attacker page: HTTP {c2['status']}, expense still exists ({c2['expenseStillExists']}) (run2-2.5-csrf.png).",
}, ["run1-2.5-csrf.png"])

# checklist ticks
for p in doc.paragraphs:
    if p.text.startswith("☐"):
        txt = p.text
        done = not txt.strip().startswith("☐  Commits pushed")
        for r in p.runs:
            r.text = r.text.replace("☐", "☑" if done else "☐")
        if not done:
            p.add_run("  [TO DO BY STUDENT: push the repository and add its link above]")

doc.save(OUT)
print("saved", OUT)
print("pdf", dk.to_pdf(OUT))
