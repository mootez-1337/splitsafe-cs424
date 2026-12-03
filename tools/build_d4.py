"""Fill the official D4 template -> deliverables/D4_SplitSafe_STRIDE_Traceability.docx/.pdf
Evidence locations are resolved against the repository: a pattern that is not found aborts the build."""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.join(ROOT, "research"))
import docxkit as dk  # noqa: E402
import d4_data as d4  # noqa: E402
from requirements import (SR_C, SR_D, SR_D_CHANGES, ORDER_D, BASELINE, SR_A_CHANGES,  # noqa: E402
                          SR_B_CHANGES, SR_C_CHANGES)

TEMPLATE = os.path.join(ROOT, "templates", "Deliverable 4 STRIDE threat modeling, final traceability and design evidence (1).docx")
OUT = os.path.join(ROOT, "deliverables", "D4_SplitSafe_STRIDE_Traceability.docx")


def locate(path, pattern):
    full = os.path.join(ROOT, path)
    if not os.path.exists(full):
        raise SystemExit(f"evidence file missing: {path}")
    if pattern is None:
        return path
    for i, line in enumerate(open(full, encoding="utf-8"), 1):
        if pattern in line:
            return f"{path}:{i}"
    raise SystemExit(f"pattern not found in {path}: {pattern!r}")


order = {rid: i for i, rid in enumerate(ORDER_D)}
evidence = sorted(d4.EVIDENCE, key=lambda e: order[e[0]])
EV = []  # (req, evid, type, location, what)
for n, (req, typ, path, pat, what) in enumerate(evidence, 1):
    EV.append((req, f"EV-{n:02d}", typ, locate(path, pat), what))
ev_by_req = {}
for req, evid, *_ in EV:
    ev_by_req.setdefault(req, []).append(evid)


def threats_for(rid):
    out = []
    for t in d4.THREATS:
        reqs = re.findall(r"(?:FR|NFR)-\d+", t[4])
        if rid in reqs or (rid in SR_D_CHANGES and t[0] in SR_D_CHANGES[rid][1]):
            out.append(t)
    return out


def source_chain(rid):
    parts = []
    if rid in BASELINE:
        parts.append("Baseline")
    if rid in SR_A_CHANGES:
        parts += re.findall(r"\bP\d\b", SR_A_CHANGES[rid][1])[:1]
    if rid in SR_B_CHANGES:
        src = SR_B_CHANGES[rid][1]
        parts += re.findall(r"\bAP\d\b", src) + re.findall(r"MS-\d+", src)
    if rid in SR_C_CHANGES:
        parts += re.findall(r"AI-\d+", SR_C_CHANGES[rid][1])
    if rid in SR_D_CHANGES:
        parts.append("STRIDE")
    return ", ".join(dict.fromkeys(parts)) or "Baseline"


def concern(rid, text):
    ts = threats_for(rid)
    if ts:
        assets = sorted({t[1] for t in ts})
        names = {a[0]: a[1].split(" (")[0] for a in d4.ASSETS}
        return "; ".join(f"{a} {names[a]}" for a in assets)
    m = re.match(r"\(([^)]+)\)", text)
    return f"Quality concern: {m.group(1)}" if m else "Functional concern (no security asset)"


doc = dk.load(TEMPLATE)
T = doc.tables
dk.fill_kv(T[0], {
    "Name": "Mootez Benslimen",
    "Application / project idea": "SplitSafe: shared-expense tracking and splitting web app (groups, expenses, settlement payments, "
        "invitations). Starting point: SR-C from D3 (FR-01 to FR-27, NFR-01 to NFR-29, NFR-13 retired). "
        "Personas: P1 Yasmine, P2 Karim, P3 Leila; attackers AP1 credential stuffer, AP2 greedy group member.",
})
dk.fill_rows(T[1], [list(a) for a in d4.ASSETS]); dk.shrink_table(T[1], 9)
dk.fill_rows(T[3], [list(t) for t in d4.THREATS]); dk.shrink_table(T[3], 8)

c_text = {r["id"]: r["text"] for r in SR_C}
dk.fill_rows(T[4], [[rid, ch[0], c_text.get(rid, "(none: new requirement)"), ch[2], ch[1], ch[3]]
                    for rid, ch in SR_D_CHANGES.items()])
dk.shrink_table(T[4], 8)

not_addr = {r for r, _ in d4.NOT_ADDRESSED} - {"NFR-14"}
rows = []
for r in SR_D:
    rid = r["id"]
    if rid in not_addr:
        continue
    ts = threats_for(rid)
    threat = ", ".join(t[0] for t in ts) if ts else "No direct threat (functional / quality requirement)"
    rows.append([rid, source_chain(rid), concern(rid, r["text"]), threat, d4.DESIGN[rid], ", ".join(ev_by_req.get(rid, []))])
missing = [x[0] for x in rows if not x[5]]
assert not missing, f"requirements without evidence: {missing}"
dk.fill_rows(T[5], rows); dk.shrink_table(T[5], 8)

dk.fill_rows(T[6], [[req, evid, typ, loc, what] for req, evid, typ, loc, what in EV]); dk.shrink_table(T[6], 8)
dk.fill_rows(T[7], [list(x) for x in d4.NOT_ADDRESSED]); dk.shrink_table(T[7], 9)

to = dict(d4.TRADE_OFF)
to["Evidence that supports the decision"] = ", ".join(e for req in d4.TRADE_OFF_EVIDENCE for e in ev_by_req.get(req, []))
dk.fill_kv(T[8], to)

for i, w in {1: [0.55, 1.45, 1.1, 1.6, 1.8], 3: [0.5, 0.5, 0.95, 2.0, 1.0, 0.75, 0.8], 4: [0.6, 0.65, 1.4, 2.0, 0.6, 1.25],
             5: [0.6, 1.0, 1.25, 0.8, 2.15, 0.7], 6: [0.6, 0.55, 0.8, 2.1, 2.45], 7: [0.8, 5.7]}.items():
    dk.set_col_widths(T[i], w)

doc.save(OUT)
print("saved", OUT, "| evidence rows:", len(EV), "| traceability rows:", len(rows))
print("pdf", dk.to_pdf(OUT))

# machine-readable copy for D5/D6/presentation builders
import json  # noqa: E402
json.dump({"evidence": EV, "threats": d4.THREATS, "assets": d4.ASSETS},
          open(os.path.join(ROOT, "research", "d4_resolved.json"), "w"), indent=1)
