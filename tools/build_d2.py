"""Fill the official D2 template -> deliverables/D2_SplitSafe_Personas_SR-A.docx/.pdf"""
import os
import sys
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.join(ROOT, "research"))
import docxkit as dk  # noqa: E402
from d2_data import SOURCES, DATA, THEMES, CONTEXTS  # noqa: E402
from requirements import SR_A, D2_REVIEW  # noqa: E402

TEMPLATE = os.path.join(ROOT, "templates", "Deliverable 2 user personas and SR-A (1) (2).docx")
OUT = os.path.join(ROOT, "deliverables", "D2_SplitSafe_Personas_SR-A.docx")

doc = dk.load(TEMPLATE)
T = doc.tables

# --- Project
dk.fill_kv(T[0], {
    "Name": "Mootez Benslimen",
    "Application / project idea": "SplitSafe: a web application where roommates, travel companions and friends "
        "record shared expenses (amount, description, payer, participants) and see who owes whom, per group "
        "and across all of their groups. Roles: guest, member, group organizer.",
    "Track used": "Track 2 (secondary data) only.",
})

# --- Process
dk.fill_kv(T[1], {
    "The steps you followed": (
        "1. Defined the question: who shares expenses, in what situations, and what goes wrong with the tools "
        "they use today (Splitwise, Tricount, Settle Up, spreadsheets).\n"
        "2. Searched the web for user-written feedback on these apps: app-store reviews, review sites, a forum "
        "thread, and the vendor's own help article on edit permissions.\n"
        "3. Opened every page and copied short verbatim quotes (38 data points, Q1 to Q38) into a coding sheet "
        "with the source ID (S1 to S8). Pages that blocked access (an inkl news article, a Blind thread and a "
        "Money Crashers review) were dropped, not cited. Reddit could not be accessed by the tools used, so no "
        "Reddit thread is cited.\n"
        "4. Coded each data point on two dimensions: context of use and main concern.\n"
        "5. Grouped the data points manually by main concern into five subgroups (G1 to G5) and counted them, "
        "cross-tabulated against context.\n"
        "6. Merged related subgroups into three personas (P1 to P3) and chose a primary persona.\n"
        "7. Reviewed every Baseline V1 requirement against the personas' needs and recorded each change as "
        "Added / Modified / Unchanged, keeping the D1 IDs (NFR-13 stays retired).\n"
        "8. Wrote the final SR-A list."
    ),
    "Tools you used": (
        "Claude Code (Anthropic, Claude Opus 5.5): web search, opening the source pages and extracting "
        "verbatim quotes, keeping the coding sheet (research/d2_data.py in the project repository), and "
        "drafting this document. "
        "A Python script (python-docx) to fill this template. "
        "The grouping, the persona choices and every requirement decision were reviewed and decided by me. "
        "No survey, interview or AI-generated user data was used."
    ),
})

# --- Track 1 (not used)
dk.fill_kv(T[2], {
    "The survey": "Not used: Track 2 only.",
    "Where the responses": "Not applicable.",
    "Number of responses": "Not applicable.",
    "Interviews": "Not applicable.",
})

# --- Track 2 sources
dk.fill_rows(T[3], [list(s) for s in SOURCES])

# --- Cluster analysis (manual grouping)
theme_counts = Counter(d[4] for d in DATA)
cross = Counter((d[4], d[3]) for d in DATA)
ctx_order = ["H", "T", "C", "M", "U", "D"]


dk.fill_kv(T[4], {
    "The dimensions you used": (
        "Dimension 1, context of use: household/roommates, trip/outing, couple, mixed, not stated, vendor documentation.\n"
        "Dimension 2, main concern expressed (the reason the person is writing): accuracy of balances; control and "
        "transparency of changes; friction of recording expenses; trip coordination and settling up; data ownership, "
        "privacy, export and payments."
    ),
    "Method or tool": (
        "Manual affinity grouping. Each of the 38 verbatim quotes was given exactly one primary theme (the main "
        "concern) and one context code, then the quotes were sorted into groups by theme and counted. A "
        "theme-by-context table shows which situations each concern comes from. The full coding sheet is kept "
        "in research/d2_data.py in the project repository."
    ),
    "The full output": (
        "The full output is pasted directly below this table: Table A (all 38 coded data points), "
        "Table B (grouping by theme) and Table C (theme x context counts)."
    ),
    "The subgroups found": "\n".join(f"{g} {name}: {theme_counts[g]} data points" for g, name in THEMES.items()),
    "The subgroups you turned into personas": (
        "P1 comes from G3 + G1 (16 data points): people who record many recurring expenses (household) and need "
        "balances they can trust and defend. These are the largest combined groups and the everyday use of the "
        "app, so P1 is the primary persona.\n"
        "P2 comes from G4 (8 data points): people organising a one-off trip who need everyone to join quickly, "
        "no data loss during the trip, and a simple settle-up at the end.\n"
        "P3 comes from G2 + G5 (14 data points): members who are not the bookkeeper and worry about expenses being "
        "changed or removed by others, disputes, and what happens to their data.\n"
        "G3 and G1 were merged because the same household-bookkeeper role carries both concerns (volume and "
        "correctness). G2 and G5 were merged because both are about a member's control over data that others enter."
    ),
})

# full output tables, inserted right after the cluster-analysis table (in reverse so order is A, B, C)
dk.add_table_after(doc, T[4], ["Theme", "Household", "Trip/outing", "Couple", "Mixed", "Not stated", "Vendor doc", "Total"],
    [[g] + [str(cross[(g, c)]) for c in ctx_order] + [str(theme_counts[g])] for g in THEMES]
    + [["Total"] + [str(sum(cross[(g, c)] for g in THEMES)) for c in ctx_order] + [str(len(DATA))]],
    widths_in=[0.9, 0.85, 0.85, 0.7, 0.65, 0.85, 0.8, 0.6], caption="Table C. Theme x context counts")
dk.add_table_after(doc, T[4], ["Subgroup", "Data points", "Size"],
    [[f"{g} {name}", ", ".join(d[0] for d in DATA if d[4] == g), str(theme_counts[g])] for g, name in THEMES.items()],
    widths_in=[2.2, 3.7, 0.6], caption="Table B. Manual grouping by main concern")
dk.add_table_after(doc, T[4], ["ID", "Src", "Verbatim quote", "Context", "Theme"],
    [[q, s, text, CONTEXTS[c], g] for q, s, text, c, g in DATA],
    widths_in=[0.45, 0.45, 4.0, 0.9, 0.65], caption="Table A. Full output: coded data points (Track 2)")

# --- Persona summary table
dk.fill_rows(T[5], [
    ["P1", "Yasmine, 24: household treasurer of a 4-person shared flat (fictional composite)", "G3 Friction of recording many expenses + G1 Accuracy and consistent balances", "Yes (primary)"],
    ["P2", "Karim, 27: organizer of a 6-friend trip (fictional composite)", "G4 Trip coordination and settling up", "No"],
    ["P3", "Leila, 31: cautious group member who rarely records expenses (fictional composite)", "G2 Control and transparency of changes + G5 Data ownership, privacy, export and payments", "No"],
])

personas = [
    {  # P1
        "Persona name / role": "P1 (primary): Yasmine, 24, junior engineer sharing a flat with three roommates. She is the group organizer and records most bills.",
        "Goals": "Record every shared cost (rent, electricity, internet, groceries) as soon as it happens; see at any moment who owes whom; settle monthly without arguments.",
        "Relevant context of use": "Household group with 4 members; 30 to 60 expenses a month, often several on the same day after a shopping trip (Q4, Q35). Uses a phone in the shop and a laptop at home.",
        "Needs / expectations": "No limit on how many expenses she can add in a day (Q1, Q9, Q10, Q36). Exact amounts that add up (Q21, Q22). A breakdown that shows how her balance was calculated so she can explain it to roommates (Q6, Q14). Everyone must see the same balances (Q29, Q31).",
        "Pain points / constraints": "Daily entry caps in free apps; balances she cannot verify; roommates who distrust the numbers; small rounding differences that cause arguments.",
        "Access / data interaction": "Creates the household group and invites roommates (organizer). Adds, edits and deletes her own expenses, records settlement payments, reads all group expenses, balances and history.",
    },
    {  # P2
        "Persona name / role": "P2: Karim, 27, organizes a one-week trip for six friends. He is the group organizer for that trip only.",
        "Goals": "Get all six friends into the group quickly with one link; let everyone add what they pay during the trip; at the end, know the fewest transfers needed to settle (Q27, Q32).",
        "Relevant context of use": "Short-lived trip group, many expenses in a few days, some friends not yet registered (Q5). Mobile use with poor connectivity.",
        "Needs / expectations": "A shareable invitation link that he controls (can stop it working once everyone has joined). No loss of recorded expenses mid-trip (Q18). A suggested settle-up plan so nobody overpays (Q28).",
        "Pain points / constraints": "Data loss in the middle of a trip; friends who need to register first; hours spent at the end working out who owes what.",
        "Access / data interaction": "Organizer of the trip group: invites and removes members (when settled), adds expenses, may correct anyone's expense, reads all trip data. Leaves the group after settling (FR-16).",
    },
    {  # P3
        "Persona name / role": "P3: Leila, 31, member of a household group and a couples' holiday group. She seldom adds expenses and mainly checks what others record.",
        "Goals": "Be sure nobody can quietly change or remove an expense that affects what she owes (Q12, Q7); know when something changes and what changed (Q8); keep her own copy of the records; keep her data private.",
        "Relevant context of use": "Member (not organizer) in two groups; checks the app after receiving a change notification; has had money disagreements with a partner (Q20).",
        "Needs / expectations": "Only the expense creator or organizer can edit/delete (already in FR-09/FR-10). A change notice that shows who changed what. A history of changes she can read. A way to resolve wrongly recorded settlement payments (Q24). Export of group records (Q19, Q26). No resale or sharing of her data (Q25).",
        "Pain points / constraints": "In Splitwise anyone can change anything (Q7, Q12); disputes have no clear record (Q11); payments marked as made by mistake (Q24); worry about data harvesting (Q25).",
        "Access / data interaction": "Member: reads her groups' expenses, balances, history and audit trail; adds and edits only her own expenses; records settlement payments she makes; exports group data; never sees groups she is not in.",
    },
]
for t, p in zip([T[6], T[7], T[8]], personas):
    dk.fill_kv(t, p)

# --- Section 8: review
dk.fill_rows(T[9], D2_REVIEW)
dk.shrink_table(T[9], 9)

# --- Section 9: SR-A
dk.fill_rows(T[10], [[r["id"], r["text"], r["origin_a"]] for r in SR_A])
dk.shrink_table(T[10], 9)
dk.shrink_table(T[3], 9)

dk.set_col_widths(T[10], [0.65, 4.35, 1.5])
dk.set_col_widths(T[9], [0.65, 0.8, 1.15, 2.3, 1.6])
dk.set_col_widths(T[3], [0.4, 1.4, 2.0, 2.7])
os.makedirs(os.path.dirname(OUT), exist_ok=True)
doc.save(OUT)
print("saved", OUT)
print("pdf", dk.to_pdf(OUT))
