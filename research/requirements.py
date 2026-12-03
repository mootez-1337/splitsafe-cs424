"""Single source of truth for SplitSafe requirement IDs and wording.

Stages: BASELINE (D1, verbatim) -> SR-A (D2). Later stages extend this file.
IDs never change; NFR-13 is retired and never reused.
"""

BASELINE = {
    "FR-01": "The system shall allow a user to register a personal account using an email address and password.",
    "FR-02": "The system shall allow a registered user to log in and log out of their account.",
    "FR-03": "The system shall allow a logged-in user to create a new expense group with a name.",
    "FR-04": "The system shall allow a group organizer to invite others to join a group via a shareable link or email invitation.",
    "FR-05": "The system shall allow a registered user to join an existing group by accepting an invitation.",
    "FR-06": "The system shall prompt an unregistered user who accesses a shared group link to register or log in before joining the group.",
    "FR-07": "The system shall allow a group member to add an expense to a group, including amount, description, payer, and the members it is split between.",
    "FR-08": "The system shall support splitting an expense equally among selected group members.",
    "FR-09": "The system shall allow only the member who created an expense, or the group organizer, to edit that expense's amount, description, payer, and participants.",
    "FR-10": "The system shall allow only the member who created an expense, or the group organizer, to delete that expense.",
    "FR-11": "The system shall calculate, for each group, the running balance of who owes whom based on recorded expenses and settlement payments.",
    "FR-12": "The system shall display a group's full expense history, ordered by date.",
    "FR-13": "The system shall display a group's current balances showing each member's net position.",
    "FR-14": "The system shall allow a logged-in user to view a personal summary of their balances across all groups they belong to.",
    "FR-15": "The system shall allow a group organizer to remove a member from a group, provided that member's balance in the group is settled (zero).",
    "FR-16": "The system shall allow a member to leave a group, provided their balance in that group is settled (zero).",
    "FR-17": "The system shall restrict access to group data (expenses, balances, membership) to logged-in members of that group.",
    "FR-18": "The system shall display an in-app notification to group members when an expense in their group is added, edited, or deleted.",
    "FR-19": "The system shall maintain an audit trail of changes to expenses (who added, edited, or deleted, and when).",
    "FR-20": "The system shall allow a user to reset a forgotten password via a verification process (e.g., email link).",
    "FR-21": "The system shall validate expense input so that the amount is a positive number with at most two decimal places, the description is not empty, and the payer and every participant are current members of the group.",
    "FR-22": "The system shall allow a group member to record a settlement payment from one member to another, and shall update the group balances accordingly.",
    "NFR-01": "(Performance) The system shall calculate and display updated group balances within 2 seconds of an expense being added, edited, or deleted.",
    "NFR-02": "(Performance) The system shall load a group's expense history and balance view within 3 seconds under normal load.",
    "NFR-03": "(Usability) The system shall present each balance as a plain-language statement of the form \"[Member A] owes [Member B] [amount]\", with amounts shown to two decimal places.",
    "NFR-04": "(Usability) The system shall provide a responsive web interface that is fully usable on screen widths from 360 px (mobile) to 1920 px (desktop) without horizontal scrolling.",
    "NFR-05": "(Reliability) The system shall ensure expense and balance calculations remain consistent and accurate even after concurrent edits by multiple group members.",
    "NFR-06": "(Reliability) The system shall achieve at least 99.5% uptime, excluding scheduled maintenance.",
    "NFR-07": "(Security) The system shall store user passwords using an industry-standard one-way password hashing algorithm.",
    "NFR-08": "(Security) The system shall encrypt data in transit using HTTPS/TLS.",
    "NFR-09": "(Security) The system shall ensure that only authenticated, authorized group members can view or modify that group's expense data.",
    "NFR-10": "(Scalability) The system shall support groups of up to 50 members and users belonging to up to 50 groups without noticeable performance degradation.",
    "NFR-11": "(Scalability) The system shall support at least 500 concurrent users while still meeting the response times defined in NFR-01 and NFR-02.",
    "NFR-12": "(Maintainability) The system shall be built using a modular architecture that allows individual features (e.g., splitting logic, notifications) to be updated independently.",
    "NFR-14": "(Reliability, data durability) The system shall back up group and expense data at least once every 24 hours and retain each backup for at least 30 days.",
    "NFR-15": "(Compatibility) The system shall support the latest two major versions of common web browsers (Chrome, Firefox, Safari, Edge).",
    "NFR-16": "(Reliability, accuracy) The system shall store and compute monetary amounts using exact decimal arithmetic (two decimal places) and shall distribute any rounding remainder so that the shares of an expense always sum exactly to its total.",
    "NFR-17": "(Maintainability) The system shall have automated unit tests covering at least 90% of the balance-calculation and expense-splitting code.",
}

# SR-A changes (D2, persona-informed). id -> (change, persona source, new text, rationale)
SR_A_CHANGES = {
    "FR-04": ("Modified", "P2 Karim (organizer wants control of the trip link; Q5)",
              "The system shall allow a group organizer to invite others to join a group via a shareable link or email invitation; each invitation shall expire after 7 days by default, and the organizer shall be able to revoke an unused invitation at any time.",
              "P2 shares one link with a whole trip group and needs it to stop working once everyone has joined. Expiry and revocation make the invitation rule testable."),
    "FR-18": ("Modified", "P3 Leila (wants to know who changed what; Q8, Q12)",
              "The system shall display an in-app notification to every other member of a group when an expense or settlement payment in that group is added, edited, or deleted, stating who made the change, which item changed and, for edits, the previous and new amount.",
              "In the market leader notifications are optional and say little (Q8). P3 relies on the notice to spot unwanted changes, so it must name the actor and the change. Settlement payments added because wrongly marked payments were a reported problem (Q24)."),
    "FR-19": ("Modified", "P3 Leila (disputes have no record; Q11, Q20)",
              "The system shall maintain an audit trail of every addition, edit, and deletion of expenses and settlement payments, recording who made the change, when, and the previous and new values, and shall let every member of the group view the audit trail of that group.",
              "The D1 entity D8 already stores previous and new values; the requirement now says so and makes the trail visible to members, which is what P3 needs to settle disputes (Q11, Q20)."),
    "FR-22": ("Modified", "P3 Leila (payments marked as made by mistake; Q24, Q13)",
              "The system shall allow a group member to record a settlement payment that they made to, or received from, another member, and shall update the group balances accordingly; a settlement payment may be deleted only by the member who recorded it or by the group organizer.",
              "Q24 reports people marking things as paid by mistake. Limiting who records and deletes a payment mirrors FR-09/FR-10 for expenses."),
    "FR-23": ("Added", "P1 Yasmine (daily caps; Q1, Q9, Q10, Q15, Q36)",
              "The system shall allow a group member to record at least 200 expenses per group per day; it shall not impose a lower daily limit on expense entry.",
              "Daily entry limits were the most frequent complaint (G3). P1 records many costs on the same day. The number gives a testable floor."),
    "FR-24": ("Added", "P3 Leila (export and own copy; Q19, Q26)",
              "The system shall allow any member of a group to export that group's expense history and settlement payments as a CSV file.",
              "Users value having their data exported (Q26) and miss it when absent (Q19)."),
    "FR-25": ("Added", "P2 Karim (settling up at the end of a trip; Q27, Q28, Q32)",
              "The system shall show, for each group, a suggested list of settlement transfers that settles all balances in no more transfers than the number of members with a non-zero balance minus one.",
              "P2's main end-of-trip task is working out who pays whom (Q27). A bounded transfer count makes the feature testable."),
    "FR-26": ("Added", "P1 Yasmine (must be able to explain balances; Q6, Q14, Q22)",
              "The system shall allow a member to view, for any group they belong to, a breakdown of their balance listing each expense share and settlement payment that contributes to it.",
              "Several users distrust or cannot interpret balances and re-check them in spreadsheets (Q14, Q22). A breakdown lets P1 show how each number was reached."),
    "NFR-05": ("Modified", "P1 Yasmine (members see different balances; Q29, Q31)",
               "(Reliability) The system shall ensure expense and balance calculations remain consistent and accurate after concurrent edits by multiple group members, so that all members of a group viewing the group after the same set of changes see identical balances.",
               "Q29 and Q31 describe members seeing different balances. The added clause states the observable outcome, which makes the requirement testable."),
    "NFR-18": ("Added", "P2 Karim (trip data erased mid-trip; Q18)",
               "(Reliability, durability) The system shall write every expense and settlement payment to persistent storage before confirming it to the user, so that a confirmed record is never lost by an application restart.",
               "Losing a week of trip data (Q18) destroys trust. NFR-14 covers backups; this covers confirmed writes between backups."),
    "NFR-19": ("Added", "P3 Leila (data harvesting concern; Q25)",
               "(Privacy) The system shall collect only the personal data needed for its functions (name, email address, group and expense data) and shall not share personal or expense data with third parties.",
               "Q25 shows users leaving an app they see as harvesting data. P3 needs a clear data-minimisation commitment."),
}

UNCHANGED_NOTES = {
    "FR-09": ("P3 Leila (Q7, Q12)", "Confirmed by persona data: the vendor's 'anyone can edit' design (Q7) is exactly P3's pain point (Q12). The D1 rule is kept as is."),
    "FR-10": ("P3 Leila (Q7, Q12)", "Same evidence as FR-09; kept as is."),
    "FR-16": ("P2 Karim", "Trip members leave after settling; the zero-balance rule already supports this."),
    "NFR-16": ("P1 Yasmine (Q21, Q22)", "Wrong totals were a reported failure (Q21, Q22); exact decimal arithmetic already addresses it."),
}

ORDER = [f"FR-{i:02d}" for i in range(1, 27)] + [f"NFR-{i:02d}" for i in range(1, 20) if i != 13]


def _sr_a():
    out = []
    for rid in ORDER:
        if rid in SR_A_CHANGES:
            change, src, text, _ = SR_A_CHANGES[rid]
            origin = "User Persona" if change == "Added" else f"Baseline, modified by User Persona ({src.split(' (')[0]})"
        else:
            text, origin = BASELINE[rid], "Baseline"
        out.append({"id": rid, "text": text, "origin_a": origin})
    return out


SR_A = _sr_a()

D2_REVIEW = (
    [[rid, c[0], c[1], c[2], c[3]] for rid, c in SR_A_CHANGES.items()]
    + [[rid, "Unchanged", n[0], "(No change) " + BASELINE[rid], n[1]] for rid, n in UNCHANGED_NOTES.items()]
    + [["All other FR/NFR", "Unchanged", "P1, P2, P3", "Baseline V1 wording kept (see Section 9).",
        "No persona data contradicted or extended them. NFR-13 remains retired."]]
)
