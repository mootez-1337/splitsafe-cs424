"""Final presentation (10 min): the security journey of SplitSafe -> deliverables/SplitSafe_Final_Presentation.pptx/.pdf
Structure follows the professor's guideline: users -> attackers -> requirements -> STRIDE -> architecture -> SI1/SI2/SI3 -> conclusion."""
import json
import os
import subprocess
import sys

from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "research"))
from requirements import BASELINE, SR_A, SR_B, SR_C, SR_D, AI_DECISIONS  # noqa: E402

OUT = os.path.join(ROOT, "deliverables", "SplitSafe_Final_Presentation.pptx")
NAVY, RED, GREEN, GREY, LIGHT = RGBColor(0x1F, 0x3A, 0x5F), RGBColor(0xB3, 0x26, 0x1E), RGBColor(0x1B, 0x6E, 0x3A), RGBColor(0x55, 0x5F, 0x6D), RGBColor(0xF2, 0xF4, 0xF7)
run2 = {(e["attack"], e["step"]): e for e in json.load(open(os.path.join(ROOT, "evidence", "d6", "run2-log.json")))}

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
BLANK = prs.slide_layouts[6]


def text(slide, x, y, w, h, lines, size=16, color=None, bold_first=False, font="Calibri"):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    for i, line in enumerate(lines if isinstance(lines, list) else [lines]):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        bullet = line.startswith("• ")
        r = p.add_run()
        r.text = line
        r.font.size = Pt(size)
        r.font.name = font
        if color is not None:
            r.font.color.rgb = color
        if bold_first and i == 0:
            r.font.bold = True
        p.space_after = Pt(6 if bullet else 4)
    return tb


def box(slide, x, y, w, h, fill=LIGHT, line=None):
    s = slide.shapes.add_shape(1, Inches(x), Inches(y), Inches(w), Inches(h))
    s.fill.solid(); s.fill.fore_color.rgb = fill
    if line is None:
        s.line.fill.background()
    else:
        s.line.color.rgb = line
    s.shadow.inherit = False
    return s


def card(slide, x, y, w, h, title, lines, accent=NAVY, size=13):
    box(slide, x, y, w, h)
    bar = box(slide, x, y, 0.08, h, fill=accent)
    del bar
    text(slide, x + 0.2, y + 0.08, w - 0.3, 0.4, title, size=size + 2, color=accent, bold_first=True)
    text(slide, x + 0.2, y + 0.5, w - 0.3, h - 0.55, lines, size=size, color=RGBColor(0x22, 0x2B, 0x38))


def code(slide, x, y, w, h, src, size=11):
    box(slide, x, y, w, h, fill=RGBColor(0x1E, 0x24, 0x2E))
    text(slide, x + 0.15, y + 0.1, w - 0.3, h - 0.2, src.split("\n"), size=size, color=RGBColor(0xE6, 0xED, 0xF3), font="Consolas")


def slide(title, kicker, notes):
    s = prs.slides.add_slide(BLANK)
    box(s, 0, 0, 13.333, 0.08, fill=NAVY)
    text(s, 0.5, 0.25, 9.5, 0.4, kicker.upper(), size=12, color=RED, bold_first=True)
    text(s, 0.5, 0.55, 12.3, 0.8, title, size=28, color=NAVY, bold_first=True)
    s.notes_slide.notes_text_frame.text = notes
    n = len(prs.slides)
    text(s, 12.3, 7.05, 0.8, 0.3, str(n), size=11, color=GREY)
    return s


def table(slide, x, y, w, rows, widths, size=11, header_fill=NAVY):
    t = slide.shapes.add_table(len(rows), len(rows[0]), Inches(x), Inches(y), Inches(w), Inches(0.3 * len(rows))).table
    for j, wd in enumerate(widths):
        t.columns[j].width = Inches(wd)
    for i, row in enumerate(rows):
        for j, v in enumerate(row):
            c = t.cell(i, j)
            c.text = str(v)
            for p in c.text_frame.paragraphs:
                for r in p.runs:
                    r.font.size = Pt(size)
                    r.font.bold = i == 0
                    r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF) if i == 0 else RGBColor(0x22, 0x2B, 0x38)
            c.fill.solid()
            c.fill.fore_color.rgb = header_fill if i == 0 else (LIGHT if i % 2 else RGBColor(0xFF, 0xFF, 0xFF))
    return t


def pic(slide, path, x, y, w=None, h=None):
    kw = {}
    if w: kw["width"] = Inches(w)
    if h: kw["height"] = Inches(h)
    return slide.shapes.add_picture(os.path.join(ROOT, path), Inches(x), Inches(y), **kw)


# 1 ---------------------------------------------------------------- title
s = prs.slides.add_slide(BLANK)
box(s, 0, 0, 13.333, 7.5, fill=NAVY)
text(s, 0.8, 2.2, 11.5, 1.0, "SplitSafe", size=54, color=RGBColor(0xFF, 0xFF, 0xFF), bold_first=True)
text(s, 0.8, 3.3, 11.5, 0.8, "The security journey of a shared-expense app: from user needs to a hardened implementation", size=24, color=RGBColor(0xD6, 0xEA, 0xF8))
text(s, 0.8, 5.4, 11.5, 0.9, ["Mootez Benslimen · CS424 Secure Software Design and Development · MedTech", "December 2026"], size=16, color=RGBColor(0xD6, 0xEA, 0xF8))
s.notes_slide.notes_text_frame.text = "(15 s) Introduce yourself and the one-line idea: groups record shared costs, SplitSafe computes who owes whom. Today: how its security evolved, not a tour of the deliverables."

# 2 ---------------------------------------------------------------- users
s = slide("Who uses SplitSafe, and what they need", "1 · Understanding the application and its users",
          "(1 min 15) Explain the app in one sentence. Personas come from 38 real quotes (app-store reviews, Trustpilot, Mumsnet, Splitwise help centre), grouped by hand into 5 concerns. "
          "Key insight: in the market leader anyone can edit anything (Splitwise help article) and users complain of expenses 'inadvertently edited and removed by any member'. "
          "That already pushed security-relevant requirements into SR-A, before any attacker thinking.")
text(s, 0.5, 1.45, 12.3, 0.5, "Groups (flatmates, trips) record expenses → SplitSafe computes balances and \"[A] owes [B] 12.50\". Roles: guest, member, group organizer.", size=16, color=GREY)
card(s, 0.5, 2.1, 4.0, 2.4, "P1 Yasmine · treasurer (primary)", ["Records 30–60 bills a month", "\"I checked it in a spreadsheet and they were wrong\"", "→ exact money, balance breakdown, no daily cap"])
card(s, 4.67, 2.1, 4.0, 2.4, "P2 Karim · trip organizer", ["One invite link for 6 friends", "\"erased all of the data from a weeklong trip\"", "→ invitation control, no lost records, settle-up plan"])
card(s, 8.84, 2.1, 4.0, 2.4, "P3 Leila · cautious member", ["Rarely records, checks a lot", "\"edited and removed by any member of the group\"", "→ who-changed-what notices, visible audit trail, privacy"], accent=RED)
text(s, 0.5, 4.75, 12.3, 0.4, "Security-relevant SR-A changes already driven by users", size=16, color=NAVY, bold_first=True)
table(s, 0.5, 5.2, 12.3, [
    ["Req.", "SR-A (persona-informed)", "From"],
    ["FR-18 / FR-19", "Notification names the actor and old/new amount; audit trail visible to every member", "P3 (Q8, Q12)"],
    ["FR-22", "Only the recorder or organizer may delete a settlement payment", "P3 (Q24: \"mark stuff as paid by mistake\")"],
    ["FR-04 · NFR-19", "Invitations expire (7 days) and can be revoked · data minimisation, no third-party sharing", "P2 · P3 (Q25)"],
], [1.6, 7.6, 3.1], size=12)

# 3 ---------------------------------------------------------------- attackers
s = slide("Thinking like an attacker changed the picture", "2 · From user personas to attacker personas",
          "(1 min 15) Two attackers that differ in access. AP1 is external and automated, grounded in OWASP and the PayPal incident. AP2 is an ordinary member, grounded in OWASP BOLA and a real IDOR in SplitPro, an open-source expense splitter. "
          "Key realisation: the most dangerous attacker is already inside the group. User personas wanted trust between friends; AP2 shows why the server must enforce it.")
card(s, 0.5, 1.5, 6.0, 2.55, "AP1 · external credential stuffer", ["Leaked email/password lists + automation", "Real case: ~35,000 PayPal accounts in 3 days (Dec 2022) with reused passwords", "MS-01 stuffing /login · MS-05 account enumeration via reset"], accent=RED)
card(s, 6.83, 1.5, 6.0, 2.55, "AP2 · curious / greedy group member", ["Has a normal account, a browser, dev tools", "Real case: SplitPro – increment userId to read every user's email", "MS-02 change group ID in URL · MS-03 edit others' expenses · MS-04 guess invite links"], accent=RED)
text(s, 0.5, 4.3, 12.3, 0.4, "What changed in the requirements (SR-A → SR-B)", size=16, color=NAVY, bold_first=True)
table(s, 0.5, 4.75, 12.3, [
    ["Req.", "Before (SR-A)", "After (SR-B)", "Misuse"],
    ["FR-17", "Group data restricted to members", "Checked on the server for every ID; non-member gets the same 404 as a missing ID", "MS-02"],
    ["FR-09", "Only creator or organizer edits", "+ enforced server-side; creator/group never taken from client input", "MS-03"],
    ["NFR-20 (new)", "—", "10 attempts / IP / 15 min, lockout after 5 failures, generic error", "MS-01"],
    ["NFR-22 (new)", "—", "Random UUIDs instead of sequential IDs", "MS-02"],
], [1.5, 3.2, 6.4, 1.2], size=12)

# 4 ---------------------------------------------------------------- requirement evolution
s = slide("Requirements grew from 38 to 57, each change traced", "2 · Evolving security requirements (SR-B → SR-C → SR-D)",
          "(1 min) The chart is the whole story in numbers. The AI review (standardized course prompt, run unchanged) gave 48 suggestions; I accepted 29, modified 13 and rejected 6 with reasons. "
          "Example of a modification: AI-24 wanted every payment to wait for confirmation; that hurt P1, so instead the recipient is notified and can delete it. "
          "FR-17 on the right shows how one requirement hardened at each stage.")
cd = CategoryChartData()
cd.categories = ["Baseline (D1)", "SR-A users", "SR-B attackers", "SR-C AI review", "SR-D STRIDE"]
cd.add_series("Requirements", (len(BASELINE), len(SR_A), len(SR_B), len(SR_C), len(SR_D)))
ch = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(0.5), Inches(1.5), Inches(6.2), Inches(3.6), cd).chart
ch.has_legend = False
ch.plots[0].has_data_labels = True
ch.plots[0].data_labels.font.size = Pt(14)
ch.plots[0].data_labels.position = XL_LABEL_POSITION.OUTSIDE_END
ch.series[0].format.fill.solid(); ch.series[0].format.fill.fore_color.rgb = NAVY
ch.category_axis.tick_labels.font.size = Pt(11)
ch.value_axis.visible = False
ch.value_axis.has_major_gridlines = False
dec = [d[0] for d in AI_DECISIONS.values()]
card(s, 0.5, 5.3, 6.2, 1.6, f"AI review: {len(dec)} suggestions", [f"{dec.count('Accepted')} accepted · {dec.count('Modified')} modified · {dec.count('Rejected')} rejected (each justified)", "Added e.g. CSRF tokens (AI-09), SQL parameterization (AI-19), CSV-injection escaping (AI-21)"])
text(s, 7.0, 1.5, 5.8, 0.4, "One requirement, four stages: FR-17", size=16, color=NAVY, bold_first=True)
steps = [("Baseline", "Restrict group data to logged-in members of that group."),
         ("SR-B · AP2, MS-02", "Check membership on the server for every request with a group/expense/settlement/invitation ID; same 'not found' for non-members."),
         ("SR-C · AI-34", "…and deny the request if the check itself fails (fail closed)."),
         ("Implemented", "src/authz.js member() · 70 permission-matrix tests")]
y = 2.0
for head, body in steps:
    box(s, 7.0, y, 5.8, 1.12)
    text(s, 7.15, y + 0.05, 5.5, 0.3, head, size=13, color=RED, bold_first=True)
    text(s, 7.15, y + 0.38, 5.5, 0.75, body, size=12)
    y += 1.22

# 5 ---------------------------------------------------------------- STRIDE
s = slide("STRIDE: 20 threats on 10 assets, 3 gaps found", "3 · Threat modeling",
          "(1 min) STRIDE was applied asset by asset. Most threats were already covered by SR-C, which shows the earlier stages worked. But STRIDE on the receipt store found two gaps (T-07 malicious upload, T-12 receipt disclosure) and one on the session secret (T-13). "
          "Those became FR-28 and NFR-30, the only STRIDE changes, so SR-D has 57 requirements.")
table(s, 0.5, 1.5, 7.3, [
    ["STRIDE", "Example threat (asset)", "Covered by"],
    ["Spoofing", "T-01 credential stuffing on /login (A-01)", "NFR-20, NFR-07"],
    ["Tampering", "T-04 member edits others' expense (A-03)", "FR-09, NFR-27"],
    ["Repudiation", "T-09 fake 'I paid' recorded then denied", "FR-19, FR-22"],
    ["Info. disclosure", "T-10 IDOR across groups (A-03)", "FR-17, NFR-22"],
    ["Denial of service", "T-16 victim locked out on purpose", "NFR-20 (reset unlocks)"],
    ["Elevation", "T-19 leaked invite link", "FR-04, FR-05"],
], [1.7, 3.8, 1.8], size=12)
card(s, 8.1, 1.5, 4.7, 4.9, "Gaps STRIDE revealed → SR-D", [
    "T-07 (Tampering): HTML/SVG disguised as a receipt; ../ in file name",
    "T-12 (Disclosure): guessing a receipt URL",
    "→ FR-28: type from file content, stored outside web root under a random name, member-only download",
    "",
    "T-13 (Disclosure): session secret committed to Git → forged cookies",
    "→ NFR-30: secrets only in git-ignored .env, app refuses to start without a 256-bit secret",
], accent=RED, size=13)

# 6 ---------------------------------------------------------------- DFD
s = slide("The DFD showed where attacks cross a boundary", "3 · Diagrams → trust boundaries and attack points",
          "(1 min) Walk the diagram left to right: untrusted browser, server processes, data stores, mail provider. Threat IDs sit on the element they target. "
          "The privilege boundary TB-04 (member → another group's data) is the riskiest because AP2 is already inside TB-01: authentication alone does not stop him. That is why authorization got its own process in the diagram and its own service in the code.")
pic(s, "design/dfd.png", 0.4, 1.45, w=9.1)
card(s, 9.7, 1.45, 3.2, 5.6, "Boundaries", [
    "TB-01 browser → server: creds, cookie, forms, files",
    "TB-02 server → data stores: SQL, files, audit",
    "TB-03 server → email provider: reset / invite links",
    "TB-04 member → other group's data (riskiest: AP2)",
    "TB-05 member → organizer functions",
    "TB-06 operator → server: secret, npm packages",
], size=12)

# 7 ---------------------------------------------------------------- architecture
s = slide("From requirements to a layered request pipeline", "4 · Secure architecture and design",
          "(1 min) Every request passes the same chain, each step answering one requirement or threat. The two decisions that matter most: "
          "1) a central authorization service, because AP2 is an insider and a check forgotten in one route is an IDOR; 2) server-side sessions with CSRF tokens instead of a JWT in the browser, because logout and password reset must be able to kill a stolen session.")
pic(s, "design/pipeline.png", 0.5, 1.5, w=12.3)
card(s, 0.5, 3.4, 6.05, 3.5, "Decision 1 · central authorization service", [
    "Every route gets data only through src/authz.js",
    "Non-member and missing ID → same 404 (no existence leak)",
    "Exception during a check → request denied (fail closed)",
    "Why: one place to audit and test; addresses T-04, T-10, AP2",
    "Rejected: per-route checks (easy to forget), row-level security (not in SQLite)",
], size=13)
card(s, 6.75, 3.4, 6.05, 3.5, "Decision 2 · server-side sessions + CSRF token", [
    "Opaque cookie (HttpOnly, SameSite=Lax), session row in SQLite",
    "Regenerated at login, destroyed at logout, 30 min / 12 h",
    "Synchronizer token on every POST, even multipart",
    "Why: revocable sessions (FR-02, FR-20, FR-27); addresses T-02, T-05, AP1",
    "Rejected: JWT in localStorage (cannot be revoked, readable by XSS)",
], size=13)

# 8 ---------------------------------------------------------------- SI1
x = run2[("xss", "stored payload viewed by another member")]
u = lambda k: run2[("upload", k)]["status"]  # noqa: E731
s = slide("SI1 · Inputs and outputs: five real attacks, five blocked", "5 · Secure implementation and hardening",
          "(1 min 15) These attacks were run with a real browser against the local app (scripts/d6-attacks.mjs), then re-run as the retest. "
          "Show the XSS screenshot: Bob opens the page and sees the payload as text, zero alerts. Show the allow-list snippet: zod drops createdBy and groupId, so mass assignment changes nothing. "
          "Honest note: the app was designed safe, so the reports say 'already safe because…' with file and line. Testing did find one real bug (a 500 on invalid expense input), fixed before release.")
table(s, 0.5, 1.5, 6.9, [
    ["Attack (D6)", "Result", "Why it failed"],
    ["SQL injection ' OR '1'='1", f"{run2[('sqli','login bypass attempt')]['status']}, stored as text", "Prepared statements only (NFR-26)"],
    ["Mass assignment createdBy=…", "Ignored, creator = Carol", "zod allow-list (NFR-27)"],
    ["Stored XSS <script>", f"{x['dialogs']} alerts, escaped", "EJS <%= %> + CSP (NFR-25)"],
    ["Upload HTML as .png / 3 MB", f"{u('htmlAsPng')} / {u('tooBig')}", "Magic bytes, 2 MB (FR-28)"],
    ["CSRF from another port", f"{run2[('csrf','cross-origin auto-submitting form')]['status']}, expense kept", "Synchronizer token (NFR-23)"],
], [2.5, 2.0, 2.4], size=12)
code(s, 0.5, 4.6, 6.9, 2.4, "// src/validation.js – explicit allow-list (NFR-27)\nexpense: z.object({\n  description: z.string().trim().min(1).max(500),\n  amount, payerId: uuid, participants: idList,\n  date: z.string().regex(/^\\d{4}-\\d{2}-\\d{2}$/),\n}),  // unknown keys (createdBy, groupId…) are dropped", size=12)
pic(s, "evidence/d6/run2-2.3-xss.png", 7.65, 1.5, w=5.2)

# 9 ---------------------------------------------------------------- SI2
s = slide("SI2 · Authentication against the credential stuffer", "5 · Secure implementation and hardening",
          "(1 min) Each control maps to AP1's behaviour: automation is slowed by the per-IP limit and lockout, reused passwords are blocked by the common-password list, a leaked database is protected by Argon2id, and enumeration is prevented by identical responses. "
          "Self-audit (D7): no secret in Git history, session ID changes at login, logout kills the server session; no JWT or OAuth to get wrong. Biggest remaining gap: no MFA.")
table(s, 0.5, 1.5, 7.4, [
    ["Control", "Implementation", "Req. / threat"],
    ["Password storage", "Argon2id (Node crypto.argon2), 19 MiB, t=2, p=1, random salt", "NFR-07 / T-01"],
    ["Throttling", "10 tries / IP / 15 min on login, register, reset, invite", "NFR-20 / T-01"],
    ["Lockout", "5 failures → 15 min; owner emailed; reset unlocks", "NFR-20 / T-16"],
    ["No enumeration", "Same page for unknown email / wrong password / reset", "FR-01, FR-20 / T-11"],
    ["Sessions", "Regenerate at login, destroy at logout, 30 min / 12 h", "FR-02 / T-02"],
    ["Reset", "256-bit token, hash stored, 30 min, single use, ends sessions", "FR-20 / T-03"],
], [1.6, 4.2, 1.6], size=12)
code(s, 8.1, 1.5, 4.75, 2.6, "// src/routes/auth.js – POST /login\nreq.session.regenerate((err) => {\n  req.session.userId = user.id;\n  req.session.createdAt = Date.now();\n  secEvent(logger, req, 'login_success');\n  req.session.save(() =>\n    res.redirect(returnTo));\n});", size=12)
card(s, 8.1, 4.3, 4.75, 2.7, "D7 self-audit (checked in code and Git)", [
    "Secret in Git history: No",
    "Session ID predictable / unchanged at login: No",
    "Logout only client-side: No",
    "JWT / refresh / OAuth pitfalls: N/A (not used)",
    "Top fix: TOTP MFA",
], accent=GREEN, size=13)

# 10 ---------------------------------------------------------------- SI3
s = slide("SI3 · Authorization, secrets, dependencies, logging, CI", "5 · Secure implementation and hardening",
          "(1 min 15) Authorization: the permission matrix from the design was turned into 70 automated tests, 14 actions × 5 roles; I also mutated the code (removed the creator check) and the tests failed, so they really test something. "
          "Secrets in .env only; dependencies pinned with a lock file and audited (0 vulnerabilities); security events as JSON without secrets; CI runs tests, the coverage threshold and npm audit with a read-only token.")
table(s, 0.5, 1.5, 6.4, [
    ["Action", "Anon", "Outsider", "Member", "Creator", "Organizer"],
    ["View group", "login", "404", "200", "200", "200"],
    ["Edit / delete expense E", "login", "404", "403", "302 ✓", "302 ✓"],
    ["Delete settlement", "login", "404", "403", "302 ✓", "302 ✓"],
    ["Create / revoke invite", "login", "404", "403", "403", "302 ✓"],
    ["Remove member", "login", "404", "403", "403", "302 ✓"],
], [2.1, 0.8, 0.9, 0.85, 0.85, 0.9], size=11)
text(s, 0.5, 3.45, 6.4, 0.5, "70 matrix tests + 74 other tests = 144 passing · money.js 100 % line coverage", size=13, color=GREEN, bold_first=True)
code(s, 0.5, 4.0, 6.4, 3.0, "// src/authz.js – deny by default\nmember(req, gid) {\n  const m = membershipStmt.get(gid, req.session.userId);\n  if (!m) deny(req, 'group', gid); // logs + 404\n  return { group: …, isOrganizer: m.role === 'organizer' };\n},", size=12)
card(s, 7.15, 1.5, 5.7, 2.3, "Secrets & dependencies", [
    "SESSION_SECRET only in git-ignored .env; start refused if < 256 bits (NFR-30)",
    "package-lock.json + npm audit: 0 vulnerabilities (NFR-29)",
    "DB file mode 600; server bound to 127.0.0.1",
], size=12)
card(s, 7.15, 3.95, 5.7, 1.55, "Monitoring & logging (NFR-21)", ["JSON events: login, lockout, access_denied, csrf_rejected, export…", "Never passwords, tokens or session IDs"], size=12)
code(s, 7.15, 5.6, 5.7, 0.75, '{"event":"access_denied","userId":"69ea…","ip":"127.0.0.1",\n "what":"group","id":"1\' OR \'1\'=\'1"}', size=10)
text(s, 7.15, 6.45, 5.7, 0.6, "CI (.github/workflows/ci.yml): npm ci --ignore-scripts → tests + 90 % coverage gate → npm audit; token permissions: contents: read", size=12, color=GREY)

# 11 ---------------------------------------------------------------- conclusion
s = slide("Conclusion: what changed, what is still open", "6 · Conclusion",
          "(45 s) Summarise the chain: users told us trust and correctness matter; attackers showed the insider is the main risk; STRIDE caught upload and secret gaps; the design centralised authorization and kept sessions revocable; the implementation was proven with real attacks and 144 tests. "
          "Be honest about limits. Then switch to the demo video.")
card(s, 0.5, 1.5, 6.1, 5.4, "Security evolution", [
    "User needs → trust between members (who changed what, audit trail)",
    "Attackers → the insider (AP2) is the main risk; outsiders automate (AP1)",
    "Requirements 38 → 57; AI review 48 suggestions, all decided",
    "STRIDE → 20 threats, 3 gaps closed (uploads, secret)",
    "Design → central authorization, revocable sessions, layered pipeline",
    "Implementation → 5 attacks blocked, 144 tests, CI gate",
], accent=GREEN, size=14)
card(s, 6.85, 1.5, 6.0, 5.4, "Remaining limitations", [
    "No MFA: a reused password that passes the rate limit still works",
    "HTTPS only configured for production; local demo is plain HTTP",
    "No email verification (AI-02 rejected); mail is a local outbox",
    "Payments count before the recipient confirms (trade-off with P1)",
    "No backups, load tests or uptime monitoring (NFR-01/02/06/11/14)",
    "Peer review of the design still to be done with a classmate",
], accent=RED, size=14)

# 12 ---------------------------------------------------------------- demo
s = slide("Demo: normal use, then the attacks", "Demo video",
          "(remaining time) Play the demo video, recorded with the script in DEMO_SCRIPT.md.")
table(s, 0.5, 1.6, 12.3, [
    ["#", "What the video shows", "Expected system response"],
    ["1", "Alice logs in, adds an expense with a receipt, Bob sees the notification and balances update", "Balances '[A] owes [B]', notification names Alice and the amount"],
    ["2", "Carol (member) edits Alice's expense URL / Bob changes the group ID in the address bar", "403 'Not allowed' / generic 404"],
    ["3", "Stored XSS description, then Bob opens the group", "Payload shown as text, no alert"],
    ["4", "Attacker page on another port auto-submits a delete", "403 'Request blocked', expense still there"],
    ["5", "Upload an HTML file renamed .png", "400 'Upload rejected'"],
    ["6", "Six wrong passwords, then the right one", "Generic error, account locked, lockout email in outbox"],
    ["7", "Audit trail page; security log in the terminal", "Every change and every denial recorded"],
], [0.5, 6.4, 5.4], size=13)

prs.save(OUT)
print("saved", OUT, len(prs.slides), "slides")
subprocess.run(["soffice", "-env:UserInstallation=file:///tmp/cs424-lo-profile", "--headless", "--convert-to", "pdf",
                "--outdir", os.path.dirname(OUT), OUT], check=True, timeout=180, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
print("pdf ok")
