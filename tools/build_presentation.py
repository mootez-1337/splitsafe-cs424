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


def shotpic(slide, path, x, y, w, label, h=None):
    """Screenshot with a thin border and a caption under it."""
    p = pic(slide, path, x, y, w=w, h=h) if h is None else pic(slide, path, x, y, h=h)
    p.line.color.rgb = RGBColor(0xAA, 0xB4, 0xC0)
    p.line.width = Pt(0.75)
    if label:
        text(slide, x, y + p.height / 914400 + 0.02, w, 0.3, label, size=10, color=GREY)
    return p


# 1 ---------------------------------------------------------------- title
s = prs.slides.add_slide(BLANK)
box(s, 0, 0, 13.333, 7.5, fill=NAVY)
text(s, 0.8, 2.2, 11.5, 1.0, "SplitSafe", size=54, color=RGBColor(0xFF, 0xFF, 0xFF), bold_first=True)
text(s, 0.8, 3.3, 11.5, 0.8, "The security journey of a shared-expense app: from user needs to a hardened implementation", size=24, color=RGBColor(0xD6, 0xEA, 0xF8))
text(s, 0.8, 5.4, 11.5, 0.9, ["Mootez Benslimen · CS424 Secure Software Design and Development · MedTech", "December 2026"], size=16, color=RGBColor(0xD6, 0xEA, 0xF8))
s.notes_slide.notes_text_frame.text = "(15 s) Introduce yourself and the one-line idea: groups record shared costs, SplitSafe computes who owes whom. Today: how its security evolved, not a tour of the deliverables."

# 1b ---------------------------------------------------------------- journey
s = slide("The security journey in one picture", "Roadmap",
          "(30 s) This is the plan of the talk and of the project: each stage produced requirements that the next stage challenged. Red boxes are the attacker-driven stages. I will show the most important examples, not every deliverable.")
pic(s, "design/journey.png", 0.5, 1.6, w=12.3)
parts = [("1", "Users", "who needs what"), ("2", "Attackers", "new risks → SR-B / SR-C"), ("3", "Threats", "STRIDE, DFD, sequences"),
         ("4", "Architecture", "mechanisms"), ("5", "SI1 · SI2 · SI3", "implementation + attacks"), ("6", "Conclusion", "limits")]
for i, (n_, h_, b_) in enumerate(parts):
    x0 = 0.5 + i * 2.07
    box(s, x0, 3.4, 1.95, 1.9)
    text(s, x0 + 0.12, 3.48, 1.75, 0.5, n_, size=24, color=RED, bold_first=True)
    text(s, x0 + 0.12, 4.0, 1.75, 0.4, h_, size=14, color=NAVY, bold_first=True)
    text(s, x0 + 0.12, 4.65, 1.75, 0.5, b_, size=12, color=GREY)
text(s, 0.5, 5.75, 12.3, 1.0, ["Evidence for every claim is in the repository: tests, D6 attack screenshots, a demo video recorded against the running app, and the security log it produced."], size=15, color=GREY)

# 2 ---------------------------------------------------------------- users
s = slide("Who uses SplitSafe, and what they need", "1 · Understanding the application and its users",
          "(1 min) Explain the app with the screenshot: a group, who owes whom, the expense list. Personas come from 38 real quotes (app-store reviews, Trustpilot, Mumsnet, Splitwise help centre). "
          "Key insight: in the market leader anyone can edit anything, and users complain of expenses 'inadvertently edited and removed by any member'. "
          "That already pushed security-relevant requirements into SR-A, before any attacker thinking.")
card(s, 0.5, 1.5, 2.55, 2.75, "P1 Yasmine", ["Household treasurer (primary)", "\"I checked it in a spreadsheet and they were wrong\"", "→ exact money, breakdown"], size=12)
card(s, 3.2, 1.5, 2.55, 2.75, "P2 Karim", ["Trip organizer", "\"erased all of the data from a weeklong trip\"", "→ invite control, no lost data"], size=12)
card(s, 5.9, 1.5, 2.55, 2.75, "P3 Leila", ["Cautious member", "\"edited and removed by any member of the group\"", "→ who-changed-what, audit"], accent=RED, size=12)
shotpic(s, "evidence/demo/02-group-page.png", 8.7, 1.5, 4.15, "The app: a group page (demo recording)")
text(s, 0.5, 4.45, 8.0, 0.4, "Security-relevant SR-A changes already driven by users", size=15, color=NAVY, bold_first=True)
table(s, 0.5, 4.9, 8.0, [
    ["Req.", "SR-A (persona-informed)", "From"],
    ["FR-18 / FR-19", "Notification names the actor and amount; audit trail visible to all", "P3 (Q8, Q12)"],
    ["FR-22", "Only recorder or organizer may delete a settlement payment", "P3 (Q24)"],
    ["FR-04 · NFR-19", "Invitations expire and can be revoked · data minimisation", "P2 · P3 (Q25)"],
], [1.4, 5.2, 1.4], size=11)
shotpic(s, "evidence/demo/03-notification.png", 8.7, 4.45, 4.15, "Bob is told who changed what (FR-18)")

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

# 6b ---------------------------------------------------------------- sequence diagrams
s = slide("Sequence diagrams showed the exact attack points", "3 · Diagrams → trust boundaries and attack points",
          "(1 min) The DFD shows where data crosses a boundary; the sequence diagrams show WHEN in a request the attacker gets a chance. "
          "Left: AP2 controls the ID in the URL, so the check must happen after the session and before any data is read, in one place. "
          "Right: the browser attaches the cookie to a forged request automatically, and since same host + different port counts as same site, SameSite=Lax is not enough; only a token the attacker cannot read stops it.")
pic(s, "design/seq-authz.png", 0.4, 1.45, w=6.6)
pic(s, "design/seq-csrf.png", 7.2, 1.45, w=5.7)
box(s, 0.4, 6.0, 6.6, 1.0, fill=RGBColor(0xFD, 0xED, 0xEC))
text(s, 0.55, 6.05, 6.4, 0.9, ["Attack point: the ID comes from the attacker (T-04, T-10)", "→ one central check, deny by default, 404 = no existence leak"], size=12, color=RED)
box(s, 7.2, 6.0, 5.7, 1.0, fill=RGBColor(0xFD, 0xED, 0xEC))
text(s, 7.35, 6.05, 5.5, 0.9, ["Attack point: cookie sent automatically (T-05)", "→ synchronizer token on every POST, even multipart"], size=12, color=RED)

# 7 ---------------------------------------------------------------- architecture
s = slide("From requirements to a secure architecture", "4 · Secure architecture and design",
          "(1 min) Every request passes the same chain, each step answering one requirement or threat; data stores are reachable only through prepared statements. "
          "The two decisions that matter most: 1) a central authorization service, because AP2 is an insider and a check forgotten in one route is an IDOR; "
          "2) server-side sessions with CSRF tokens instead of a JWT in the browser, because logout and password reset must be able to kill a stolen session. "
          "How it evolved: the first design had per-route checks; the D3 attacker work moved them into one service, and STRIDE added the upload rules and the secret check.")
pic(s, "design/architecture.png", 0.5, 1.45, w=12.3)
card(s, 0.5, 4.85, 6.05, 2.2, "Decision 1 · central authorization service", [
    "Every route gets data only through src/authz.js; missing ID and non-member → same 404; error → deny",
    "Why: one place to audit and test (T-04, T-10, AP2) · Rejected: per-route checks",
], size=12)
card(s, 6.75, 4.85, 6.05, 2.2, "Decision 2 · server-side sessions + CSRF token", [
    "Opaque HttpOnly cookie, regenerated at login, destroyed at logout, 30 min / 12 h",
    "Why: revocable (FR-02, FR-20, FR-27), not readable by XSS · Rejected: JWT in localStorage",
], size=12)

# 8 ---------------------------------------------------------------- SI1
x = run2[("xss", "stored payload viewed by another member")]
u = lambda k: run2[("upload", k)]["status"]  # noqa: E731
s = slide("SI1 · Inputs and outputs: real attacks, all blocked", "5 · Secure implementation and hardening",
          "(1 min 15) These attacks were run with a real browser against the local app (D6 script, then a retest, and again in the demo video). "
          "Screenshots: the XSS payload is shown as text with zero alerts; the attacker page's forged delete gets 403; the HTML file renamed .png is rejected from its bytes. "
          "The allow-list snippet is why mass assignment changed nothing. Honest note: the app was designed safe, so the reports say 'already safe because…' with file and line; testing did find one real bug (a 500 on invalid input), fixed before release.")
table(s, 0.5, 1.5, 6.4, [
    ["Attack", "Result", "Control (req.)"],
    ["SQL injection ' OR '1'='1", f"{run2[('sqli','login bypass attempt')]['status']}, stored as text", "Prepared statements (NFR-26)"],
    ["Mass assignment createdBy=…", "Ignored", "zod allow-list (NFR-27)"],
    ["Stored XSS <script>", f"{x['dialogs']} alerts, escaped", "EJS <%= %> + CSP (NFR-25)"],
    ["Upload HTML as .png / 3 MB", f"{u('htmlAsPng')} / {u('tooBig')}", "Magic bytes, 2 MB (FR-28)"],
    ["CSRF from another port", f"{run2[('csrf','cross-origin auto-submitting form')]['status']}, expense kept", "CSRF token (NFR-23)"],
], [2.4, 1.7, 2.3], size=11)
code(s, 0.5, 4.75, 6.4, 2.25, "// src/validation.js – explicit allow-list (NFR-27)\nexpense: z.object({\n  description: z.string().trim().min(1).max(500),\n  amount, payerId: uuid, participants: idList,\n  date: z.string().regex(/^\\d{4}-\\d{2}-\\d{2}$/),\n}),  // unknown keys (createdBy, groupId…) are dropped", size=11)
shotpic(s, "evidence/demo/06-xss-escaped.png", 7.15, 1.5, 2.8, "XSS shown as text")
shotpic(s, "evidence/demo/07-csrf-attacker-page.png", 10.1, 1.5, 2.8, "Attacker page (port 4000)")
shotpic(s, "evidence/demo/08-csrf-blocked.png", 7.15, 3.5, 2.8, "Forged delete → 403")
shotpic(s, "evidence/demo/09-upload-rejected.png", 10.1, 3.5, 2.8, "HTML as .png → 400")
card(s, 7.15, 5.6, 5.75, 1.4, "Mass assignment (D6 retest)", ["Hidden fields createdBy, groupId, amount_cents, role sent by Carol: all ignored; creator stays Carol"], accent=RED, size=11)

# 9 ---------------------------------------------------------------- SI2
s = slide("SI2 · Authentication against the credential stuffer", "5 · Secure implementation and hardening",
          "(1 min) Walk the sequence diagram: per-IP limit first, then a lookup with a bound parameter; unknown email still runs a dummy Argon2id check so timing does not leak; the 5th failure locks the account and emails the owner; success regenerates the session ID. "
          "Screenshots from the demo: the same generic message for every failure, and the lockout email. Self-audit (D7): no secret in Git, ID changes at login, logout kills the server session. Biggest remaining gap: no MFA.")
pic(s, "design/seq-login.png", 0.4, 1.4, h=5.65)
table(s, 5.25, 1.5, 4.0, [
    ["Control", "Implementation"],
    ["Storage", "Argon2id, 19 MiB, t=2, p=1, salt (NFR-07)"],
    ["Throttling", "10 / IP / 15 min (NFR-20)"],
    ["Lockout", "5 failures → 15 min + email"],
    ["Enumeration", "same page + dummy hash (FR-01)"],
    ["Sessions", "regenerate / destroy, 30 min / 12 h"],
    ["Reset", "256-bit, hashed, 30 min, single use"],
], [1.15, 2.85], size=11)
card(s, 5.25, 4.55, 4.0, 2.45, "D7 self-audit (code + Git)", [
    "Secret in Git history: No",
    "Session ID unchanged at login: No",
    "Logout only client-side: No",
    "JWT / OAuth pitfalls: N/A",
    "Top fix: TOTP MFA",
], accent=GREEN, size=12)
shotpic(s, "evidence/demo/11-login-generic-error.png", 9.5, 1.5, 3.35, "Every failure: same message")
shotpic(s, "evidence/demo/13-lockout-email.png", 9.5, 4.0, 3.35, "Lockout email after the 5th failure")

# 10 ---------------------------------------------------------------- SI3
s = slide("SI3 · Authorization, secrets, dependencies, logging, CI", "5 · Secure implementation and hardening",
          "(1 min 15) Authorization: the permission matrix from the design became 70 automated tests, 14 actions × 5 roles; removing the creator check made tests fail, so they really test something. Screenshots: Bob gets 403 on Alice's expense and 404 on Dave's group; the audit trail and the security log record it. "
          "Secrets only in .env; dependencies pinned and audited (0 vulnerabilities); CI runs tests, the coverage gate and npm audit with a read-only token.")
table(s, 0.5, 1.5, 6.4, [
    ["Action", "Anon", "Outsider", "Member", "Creator", "Organizer"],
    ["View group", "login", "404", "200", "200", "200"],
    ["Edit / delete expense", "login", "404", "403", "✓", "✓"],
    ["Delete settlement", "login", "404", "403", "✓", "✓"],
    ["Create / revoke invite", "login", "404", "403", "403", "✓"],
    ["Remove member", "login", "404", "403", "403", "✓"],
], [2.1, 0.8, 0.9, 0.85, 0.85, 0.9], size=11)
text(s, 0.5, 3.45, 6.4, 0.4, "70 matrix tests + 74 others = 144 passing · money.js 100 % lines", size=13, color=GREEN, bold_first=True)
card(s, 0.5, 3.95, 3.1, 3.05, "Secrets & dependencies", [
    "SESSION_SECRET only in git-ignored .env; start refused if < 256 bits (NFR-30)",
    "Lock file + npm audit: 0 vulnerabilities (NFR-29)",
    "DB file mode 600",
], size=11)
card(s, 3.8, 3.95, 3.1, 3.05, "Logging & CI", [
    "JSON events: login, lockout, access_denied, csrf_rejected (NFR-21)",
    "Never passwords, tokens, session IDs",
    "CI: npm ci → tests + coverage gate → npm audit; permissions: read",
], size=11)
shotpic(s, "evidence/demo/04-edit-forbidden.png", 7.15, 1.5, 2.8, "Bob edits Alice's expense → 403")
shotpic(s, "evidence/demo/05-idor-404.png", 10.1, 1.5, 2.8, "Bob opens Dave's group → 404")
shotpic(s, "evidence/demo/10-audit-trail.png", 7.15, 3.5, 2.8, "Append-only audit trail")
shotpic(s, "evidence/demo/14-security-log.png", 10.1, 3.5, 2.8, "Security log (real, from demo)")
code(s, 7.15, 5.5, 5.75, 1.5, "// src/authz.js – deny by default\nconst m = membershipStmt.get(gid, req.session.userId);\nif (!m) deny(req, 'group', gid); // logs + 404", size=11)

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
s = slide("Demo: normal use, then the attacks", "Demo video (2 min, recorded against the local app)",
          "(remaining time) Play the embedded video (click it in slide-show mode). File: evidence/demo/splitsafe-demo.mp4. It was recorded by a scripted real browser (app/scripts/record-demo.mjs) against the local app with fake data; captions explain each step.")
mv = s.shapes.add_movie(os.path.join(ROOT, "evidence", "demo", "splitsafe-demo.mp4"), Inches(0.5), Inches(1.5), Inches(7.6), Inches(4.275),
                        poster_frame_image=os.path.join(ROOT, "evidence", "demo", "poster.png"), mime_type="video/mp4")
text(s, 0.5, 5.85, 7.6, 0.8, ["▶ Click the video to play (PowerPoint / LibreOffice slide show).", "File: evidence/demo/splitsafe-demo.mp4"], size=12, color=GREY)
table(s, 8.35, 1.5, 4.5, [
    ["#", "Scene → system response"],
    ["1", "Add expense + receipt → balances, notification"],
    ["2", "Edit other's expense / other group → 403 / 404"],
    ["3", "Stored XSS → shown as text, 0 alerts"],
    ["4", "CSRF from port 4000 → 403, data kept"],
    ["5", "HTML renamed .png → 400"],
    ["6", "Audit trail → every change recorded"],
    ["7", "5 wrong passwords → lockout + email"],
    ["+", "Security log written during the demo"],
], [0.4, 4.1], size=12)

prs.save(OUT)
print("saved", OUT, len(prs.slides), "slides")
subprocess.run(["soffice", "-env:UserInstallation=file:///tmp/cs424-lo-profile", "--headless", "--convert-to", "pdf",
                "--outdir", os.path.dirname(OUT), OUT], check=True, timeout=180, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
print("pdf ok")
