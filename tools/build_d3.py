"""Fill the official D3 template -> deliverables/D3_SplitSafe_Attacker_SR-B_SR-C.docx/.pdf"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.join(ROOT, "research"))
import docxkit as dk  # noqa: E402
import d3_data as d3  # noqa: E402
from requirements import SR_B, SR_C, D3_REVISION, AI_DECISIONS, SR_C_CHANGES  # noqa: E402

TEMPLATE = os.path.join(ROOT, "templates", "Deliverable 2 (1).docx")
OUT = os.path.join(ROOT, "deliverables", "D3_SplitSafe_Attacker_SR-B_SR-C.docx")
RESPONSE = open(os.path.join(ROOT, "prompts", "D3_ai_response.md")).read()
PROMPT = open(os.path.join(ROOT, "prompts", "D3_standardized_prompt.txt")).read().rstrip("\n")

# parse the AI table (only to copy suggestion text and related requirement into the decision log)
ai_rows = {}
for line in RESPONSE.splitlines():
    m = re.match(r"\|\s*(AI-\d+)\s*\|(.*)\|\s*$", line)
    if m:
        cols = [c.strip() for c in m.group(2).split("|")]
        ai_rows[m.group(1)] = cols  # suggestion, related, area, reason
assert set(ai_rows) == set(AI_DECISIONS), "every AI item must have a decision"

doc = dk.load(TEMPLATE)
T = doc.tables

dk.fill_kv(T[0], {
    "Name": "Mootez Benslimen",
    "Application / project idea": "SplitSafe: a web application where roommates, travel companions and friends record shared "
        "expenses and see who owes whom, per group and across their groups. Roles: guest, member, group organizer.",
})

# ---------------- Part 1
dk.fill_rows(T[1], [list(s) for s in d3.SOURCES]); dk.shrink_table(T[1], 9)
dk.fill_rows(T[2], [list(f) for f in d3.FACTOIDS])
dk.fill_rows(T[3], [list(g) for g in d3.GROUPS])
dk.fill_kv(T[4], {"What you moved": d3.GROUPING_NOTES})
dk.fill_rows(T[5], [[c[0], f"{c[1]}. {c[2]}"] + list(c[3:]) for c in d3.CLAIMS]); dk.shrink_table(T[5], 8)
dk.fill_kv(T[6], {
    "Persona 1 narrative": d3.NARRATIVES[0],
    "Persona 2 narrative": d3.NARRATIVES[1],
    "AI tools used": "Claude Code (Claude Opus 5.5) was used to search for and open the sources, extract the factoids with "
        "supporting quotes, and draft the tables; the grouping, claims, personas, misuse scenarios and every requirement "
        "decision were reviewed and decided by me. In Part 2 the standardized prompt was run once, unchanged, in a fresh "
        "session (see Part 2, section 1).",
})
for t, p in zip([T[7], T[8]], d3.PERSONAS):
    dk.fill_kv(t, p)
dk.fill_rows(T[9], [list(m) for m in d3.MISUSE]); dk.shrink_table(T[9], 9)
dk.fill_rows(T[10], D3_REVISION); dk.shrink_table(T[10], 8)
dk.fill_rows(T[11], [[r["id"], r["text"], r["status"], r["source"]] for r in SR_B]); dk.shrink_table(T[11], 8)

# ---------------- Part 2
dk.fill_kv(T[12], {
    "AI model": "Claude Opus 5.5 (Anthropic), model ID claude-opus-5-5",
    "Model version": "claude-opus-5-5. Run once on 2026-12-03 in a fresh Claude Code sub-agent session with no prior "
        "conversation context (no claude.ai chat available to the tooling); default settings; prompt pasted unchanged. "
        "The complete unedited response is reproduced after section 2 and kept in prompts/D3_ai_response.md.",
})

# section 2: the prompt with the two placeholders filled, then the full response
code_par = next(p for p in doc.paragraphs if p.text.startswith("You are a security requirements analyst"))
style = code_par.style
for r in list(code_par.runs):
    r._r.getparent().remove(r._r)
lines = PROMPT.split("\n")
code_par.add_run(lines[0])
last = code_par
for line in lines[1:]:
    last = dk.insert_paragraph_after(last, line, style=style)
hdr = dk.insert_paragraph_after(last, "Complete AI response (unedited, copied from prompts/D3_ai_response.md):")
hdr.style = doc.styles["Normal"]
for r in hdr.runs:
    r.bold = True
# the response table, cell text exactly as returned, then the Assumptions section verbatim
body = RESPONSE.split("-->", 1)[1]
resp_rows = [[aid] + ai_rows[aid] for aid in sorted(ai_rows)]
t_resp = dk.add_table_after(doc, hdr, ["ID", "Suggestion", "Related requirement", "Security area", "Reason"],
                            resp_rows, widths_in=[0.5, 2.6, 0.8, 0.9, 1.7], font_pt=8)
assumptions = body.split("## Assumptions", 1)[1].strip().split("\n")
last = dk.insert_paragraph_after(doc.paragraphs[0], "")  # placeholder, moved below
last._p.getparent().remove(last._p)
anchor = doc.add_paragraph("Assumptions")
for r in anchor.runs:
    r.bold = True
t_resp._tbl.addnext(anchor._p)
last = anchor
for line in assumptions:
    if line.strip():
        last = dk.insert_paragraph_after(last, line.strip())

# section 3: decision log
dk.fill_rows(T[13], [[aid, ai_rows[aid][0], ai_rows[aid][1], AI_DECISIONS[aid][0],
                      AI_DECISIONS[aid][1] + ("" if AI_DECISIONS[aid][2] == "-" else f" (goes into {AI_DECISIONS[aid][2]})")]
                     for aid in sorted(AI_DECISIONS)])
dk.shrink_table(T[13], 8)

# section 4: revision table
srb = {r["id"]: r["text"] for r in SR_B}
rev = []
for rid, (change, src, text) in SR_C_CHANGES.items():
    reasons = "; ".join(AI_DECISIONS[a.strip()][1] for a in src.split(","))
    rev.append([rid, change, src, text, reasons])
dk.fill_rows(T[14], rev); dk.shrink_table(T[14], 8)

# section 5: SR-C
dk.fill_rows(T[15], [[r["id"], r["text"], r["status"], r["source"]] for r in SR_C]); dk.shrink_table(T[15], 8)

for i, w in {2: [0.45, 5.25, 0.8], 10: [0.55, 0.7, 0.8, 1.55, 1.6, 1.3], 11: [0.6, 4.0, 0.75, 1.15],
             13: [0.6, 2.4, 0.8, 0.8, 1.9], 14: [0.6, 0.75, 0.8, 2.6, 1.75], 15: [0.6, 4.0, 0.75, 1.15],
             1: [0.4, 1.4, 2.0, 2.7], 9: [0.6, 0.5, 1.2, 1.6, 1.1, 1.5]}.items():
    dk.set_col_widths(T[i], w)

doc.save(OUT)
print("saved", OUT)
print("pdf", dk.to_pdf(OUT))
