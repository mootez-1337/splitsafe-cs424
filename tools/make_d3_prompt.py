"""Write prompts/D3_standardized_prompt.txt: the course prompt copied from the D3 template,
with only [PROJECT CONTEXT] and [SR-B] replaced."""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools")); sys.path.insert(0, os.path.join(ROOT, "research"))
import docxkit as dk
from requirements import SR_B

PROJECT_CONTEXT = (
    "SplitSafe is a web application that lets groups of people, such as roommates, travel companions or friends, "
    "record shared expenses (amount, description, payer, participants) and computes who owes whom, per group and "
    "across all of a user's groups. Roles: anonymous guest, member, and group organizer (the member who created the "
    "group); there is no global administrator. Data: user accounts, groups, group memberships, expenses, expense "
    "shares, invitations (link or email), settlement payments and audit log entries. Planned implementation: a "
    "server-rendered Node.js/Express web application with a SQLite database, server-side sessions, run locally for a "
    "university course project and later deployable behind HTTPS."
)

doc = dk.load(os.path.join(ROOT, "templates", "Deliverable 2 (1).docx"))
prompt = next(p.text for p in doc.paragraphs if p.text.startswith("You are a security requirements analyst"))
srb = "\n".join(f"{r['id']}: {r['text']}" for r in SR_B)
assert prompt.count("[PROJECT CONTEXT]") == 1 and prompt.count("[SR-B]") == 1
out = prompt.replace("[PROJECT CONTEXT]", PROJECT_CONTEXT).replace("[SR-B]", srb)
os.makedirs(os.path.join(ROOT, "prompts"), exist_ok=True)
open(os.path.join(ROOT, "prompts", "D3_standardized_prompt.txt"), "w").write(out + "\n")
print(out[:400]); print("...", len(out), "chars")
