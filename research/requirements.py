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


# ---------------------------------------------------------------- SR-B (D3 Part 1)
# id -> (change, attacker/misuse source, new text, rationale)
SR_B_CHANGES = {
    "FR-01": ("Modified", "AP1, MS-01 (F2)",
              "The system shall allow a user to register a personal account using an email address and a password of 10 to 128 characters; the email address shall be unique.",
              "Credential stuffing relies on short, reused passwords (F2). A minimum length makes the rule testable."),
    "FR-02": ("Modified", "AP1, MS-01",
              "The system shall allow a registered user to log in and log out; at login the session identifier shall be regenerated, at logout the session shall be destroyed on the server, and a session shall expire after 30 minutes of inactivity or 12 hours in total. Session cookies shall be HttpOnly, Secure and SameSite=Lax.",
              "A taken-over or stolen session must not stay valid forever; logout must really end it."),
    "FR-04": ("Modified", "AP2, MS-04",
              "The system shall allow a group organizer to invite others via a shareable link or email invitation; each invitation shall carry a random token of at least 128 bits, be valid for one group only, expire after 7 days, and be revocable by the organizer.",
              "Guessable invitation links would let any member or outsider join groups they were not invited to (MS-04)."),
    "FR-09": ("Modified", "AP2, MS-03 (F13)",
              "The system shall allow only the member who created an expense, or the group organizer, to edit that expense's amount, description, payer, and participants; this check shall be made on the server for every edit request, and the expense's creator, group and timestamps shall never be taken from client input.",
              "AP2 tampers with request IDs and fields (F13). The rule must be enforced on the server and protected against mass assignment."),
    "FR-10": ("Modified", "AP2, MS-03",
              "The system shall allow only the member who created an expense, or the group organizer, to delete that expense; this check shall be made on the server for every delete request.",
              "Same misuse as FR-09."),
    "FR-17": ("Modified", "AP2, MS-02 (F6, F9, F13)",
              "The system shall restrict access to group data (expenses, balances, membership, settlement payments, audit trail and invitations) to logged-in members of that group, checking membership on the server for every request that contains a group, expense, settlement or invitation identifier, and shall answer a non-member with the same 'not found' response as for a non-existent item.",
              "IDOR/BOLA is the main way an authenticated attacker reaches other groups' data (F6, F9). The same response hides whether an ID exists."),
    "FR-20": ("Modified", "AP1, MS-05",
              "The system shall allow a user to reset a forgotten password via an emailed link; the reset request shall give the same response whether or not the email is registered, and the link's token shall be random, stored only as a hash, single-use, and expire after 30 minutes. A successful reset shall end the user's other sessions.",
              "Different responses would let AP1 check which emails have accounts before stuffing (MS-05). Weak tokens would allow takeover."),
    "NFR-07": ("Modified", "AP1, MS-01 (F2, F5)",
               "(Security) The system shall store user passwords using Argon2id with a unique salt per password.",
               "If the database leaks, a slow, salted hash limits offline cracking and later stuffing elsewhere."),
    "NFR-20": ("Added", "AP1, MS-01 (F1, F4, F14)",
               "(Security) The system shall limit login attempts to 10 per IP address per 15 minutes and shall lock an account for 15 minutes after 5 consecutive failed logins, showing the same generic error message for a wrong email or a wrong password.",
               "Credential stuffing is automated and high-volume (F1, F4); OWASP recommends rate limiting automated tooling (F14)."),
    "NFR-21": ("Added", "AP1, AP2, MS-01, MS-02",
               "(Security) The system shall log security events (successful and failed logins, lockouts, password resets, and access-control denials) with time, user ID if known, and IP address, and shall never log passwords, reset tokens or session identifiers.",
               "Without such logs neither stuffing (MS-01) nor ID probing (MS-02) can be detected afterwards."),
    "NFR-22": ("Added", "AP2, MS-02 (F7, F9)",
               "(Security) The system shall use random, non-sequential identifiers (UUIDs) for users, groups, expenses, settlement payments and invitations in URLs and requests.",
               "Sequential IDs made enumeration trivial in SplitPro and First American (F8, F9); OWASP recommends random IDs as defence in depth (F7)."),
}

SR_B_UNCHANGED = {
    "FR-22": ("AP2, MS-03", "SR-A already limits recording to payments the member made or received and deletion to the recorder or organizer."),
    "NFR-09": ("AP2", "Still valid as the overall goal; the testable detail is now in FR-17."),
}

ORDER_B = [f"FR-{i:02d}" for i in range(1, 27)] + [f"NFR-{i:02d}" for i in range(1, 23) if i != 13]


def _sr_b():
    a = {r["id"]: r for r in SR_A}
    out = []
    for rid in ORDER_B:
        if rid in SR_B_CHANGES:
            change, src, text, _ = SR_B_CHANGES[rid]
            status = change
            source = ("Attacker persona " + src) if change == "Added" else a[rid]["origin_a"] + "; Attacker persona " + src
        else:
            text, status, source = a[rid]["text"], "Unchanged", a[rid]["origin_a"]
        out.append({"id": rid, "text": text, "status": status, "source": source})
    return out


SR_B = _sr_b()
SR_A_BY_ID = {r["id"]: r["text"] for r in SR_A}
D3_REVISION = (
    [[rid, c[0], c[1], SR_A_BY_ID.get(rid, "(none: new requirement)"), c[2], c[3]] for rid, c in SR_B_CHANGES.items()]
    + [[rid, "Unchanged", u[0], SR_A_BY_ID[rid], "(same as SR-A)", u[1]] for rid, u in SR_B_UNCHANGED.items()]
)


# ---------------------------------------------------------------- SR-C (D3 Part 2)
# Decision on every AI suggestion: AI-xx -> (decision, justification, SR-C requirement it went into or "-")
AI_DECISIONS = {
    "AI-01": ("Accepted", "Registration must not reveal registered emails, otherwise the anti-enumeration rule of FR-20 is pointless.", "FR-01"),
    "AI-02": ("Rejected", "Email verification needs real mail delivery; V1 runs locally with a console mailer. Recorded as residual risk and future work.", "-"),
    "AI-03": ("Modified", "Accepted the blocklist idea with a smaller bundled list (at least 100 of the most common passwords) that the project can ship without an external download.", "FR-01"),
    "AI-04": ("Accepted", "A real gap: no password-change requirement existed. Re-authentication and ending other sessions are cheap and testable.", "FR-27"),
    "AI-05": ("Rejected", "V1 has no change-email feature, so there is nothing to protect. If it is added later it must follow this suggestion.", "-"),
    "AI-06": ("Accepted", "Lets the owner notice an unauthorized reset or change (sent through the console mailer in the local version).", "FR-20, FR-27"),
    "AI-07": ("Accepted", "Host-header poisoning of reset links is a known takeover path; using a configured base URL costs nothing.", "FR-20"),
    "AI-08": ("Accepted", "Gives FR-20's token a testable entropy and stops reset-mail flooding.", "FR-20"),
    "AI-09": ("Accepted", "CSRF was missing from SR-B; SameSite=Lax alone is not enough.", "NFR-23"),
    "AI-10": ("Accepted", "The default in-memory store is unsuitable and a hard-coded secret would allow session forgery.", "FR-02"),
    "AI-11": ("Modified", "Accepted hashing invitation tokens and binding email invitations to the invited address; 'verified' dropped because AI-02 was rejected.", "FR-04, FR-05"),
    "AI-12": ("Accepted", "Limits the damage of a leaked link (MS-04) and enforces the NFR-10 group size.", "FR-04, FR-05"),
    "AI-13": ("Rejected", "Covered by the general per-user rate limit (NFR-24); a separate invitation quota adds complexity for little gain in V1.", "-"),
    "AI-14": ("Modified", "Accepted the Referrer-Policy header. Removing the token from the URL by redirect was not adopted: tokens are single-group, expiring and use-limited, and the page with the token loads no third-party content.", "NFR-25"),
    "AI-15": ("Accepted", "Prevents an open redirect in the login-from-invitation flow.", "FR-06"),
    "AI-16": ("Accepted", "Upper bounds were missing from FR-21 and FR-03.", "FR-03, FR-21"),
    "AI-17": ("Accepted", "The expense date was unvalidated although FR-12 orders by it.", "FR-21"),
    "AI-18": ("Accepted", "Stored XSS between group members is a real risk and was not covered.", "NFR-25"),
    "AI-19": ("Accepted", "SQL injection was not covered by any requirement.", "NFR-26"),
    "AI-20": ("Accepted", "Extends FR-09's mass-assignment protection to creation requests.", "NFR-27"),
    "AI-21": ("Accepted", "CSV export (FR-24) opens a formula-injection path against other members.", "FR-24"),
    "AI-22": ("Modified", "Instead of defining edit rights, V1 does not allow editing settlement payments at all: a wrong payment is deleted and recorded again. This is simpler and leaves a clear audit trail.", "FR-22"),
    "AI-23": ("Accepted", "Settlements had no validation rules.", "FR-22"),
    "AI-24": ("Modified", "A confirmation workflow conflicts with P1's need for quick recording. The misuse is handled instead by notifying the recipient (FR-18) and letting the recipient delete a payment recorded by the payer.", "FR-22"),
    "AI-25": ("Rejected", "A dispute feature is new functionality. In V1 participants see every new expense via notification (FR-18) and the audit trail (FR-19), and the organizer can correct it (FR-09).", "-"),
    "AI-26": ("Modified", "Edits are already blocked by FR-21 (payer and participants must be current members). Added the same rule for deletion.", "FR-10"),
    "AI-27": ("Accepted", "Makes NFR-05 testable and prevents lost updates.", "NFR-05"),
    "AI-28": ("Modified", "No role-transfer feature in V1: the organizer simply cannot leave while other members remain. Group deletion is not a V1 feature.", "FR-16"),
    "AI-29": ("Accepted", "The audit trail only protects against organizer abuse if nobody can edit it.", "FR-19"),
    "AI-30": ("Accepted", "Membership and invitation changes are as security-relevant as expense changes.", "FR-19"),
    "AI-31": ("Modified", "Accepted log-injection protection (structured JSON logging) and excluding invitation tokens. Retention and access control of logs are a deployment concern outside this local project.", "NFR-21"),
    "AI-32": ("Modified", "Accepted the extra logged events. Alerting rejected: there is no monitoring service in V1.", "NFR-21"),
    "AI-33": ("Accepted", "Generic errors and no framework banner are standard and cheap.", "NFR-28"),
    "AI-34": ("Accepted", "Access checks must deny on error.", "FR-17"),
    "AI-35": ("Accepted", "Makes NFR-08 concrete and adds clickjacking protection.", "NFR-08"),
    "AI-36": ("Accepted", "Gives NFR-08 a testable minimum (applies to the deployed version).", "NFR-08"),
    "AI-37": ("Modified", "Accepted the minimum Argon2id parameters; automatic re-hashing on parameter change left for later because parameters are not expected to change in V1.", "NFR-07"),
    "AI-38": ("Modified", "Accepted owner-only permissions on the database file. Encrypted backups rejected for V1 because backups (NFR-14) are not implemented in the local project.", "NFR-14"),
    "AI-39": ("Rejected", "Backup operations are a deployment concern; NFR-14 is listed as not addressed in this local project.", "-"),
    "AI-40": ("Rejected", "Account deletion is new functionality not in V1 scope; recorded as future work under NFR-19.", "-"),
    "AI-41": ("Accepted", "Members only need display names; hiding emails limits what AP2 can harvest (F9).", "NFR-19"),
    "AI-42": ("Accepted", "Fixes the name inconsistency between FR-01 and NFR-19 and adds a privacy notice.", "FR-01, NFR-19"),
    "AI-43": ("Modified", "Accepted a general per-user request limit with HTTP 429. The per-group daily creation cap was not adopted because the general limit already bounds it.", "NFR-24"),
    "AI-44": ("Modified", "Accepted the request-body limit. Instead of 20 groups per day, the NFR-10 cap of 50 groups per user is enforced.", "NFR-24, NFR-10"),
    "AI-45": ("Accepted", "A successful password reset clears the lockout, so an attacker cannot lock the owner out indefinitely; the owner is told about lockouts.", "NFR-20"),
    "AI-46": ("Accepted", "Other unauthenticated endpoints were not rate-limited.", "NFR-20"),
    "AI-47": ("Accepted", "Removes ambiguity about the UUID version.", "NFR-22"),
    "AI-48": ("Accepted", "Vulnerable dependencies are a common entry point.", "NFR-29"),
}

SR_C_CHANGES = {
    "FR-01": ("Modified", "AI-01, AI-03, AI-42",
              "The system shall allow a user to register a personal account with a unique email address, a display name of 1 to 50 characters, and a password of 10 to 128 characters that is not in the application's list of common passwords; the registration response shall not reveal whether the email address was already registered."),
    "FR-02": ("Modified", "AI-10",
              "The system shall allow a registered user to log in and log out; sessions shall be kept in a persistent server-side store and signed with a secret of at least 256 bits loaded from configuration; at login the session identifier shall be regenerated, at logout the session shall be destroyed on the server, and a session shall expire after 30 minutes of inactivity or 12 hours in total. Session cookies shall be HttpOnly, Secure (when served over HTTPS) and SameSite=Lax."),
    "FR-03": ("Modified", "AI-16, AI-44",
              "The system shall allow a logged-in user to create a new expense group with a name of 1 to 100 characters, up to the limit of 50 groups per user (NFR-10)."),
    "FR-04": ("Modified", "AI-11, AI-12",
              "The system shall allow a group organizer to invite others via a shareable link or email invitation; each invitation shall carry a random token of at least 128 bits stored only as a hash, be valid for one group only, expire after 7 days, be usable at most 10 times (a shareable link) or once (an email invitation), and be revocable by the organizer."),
    "FR-05": ("Modified", "AI-11, AI-12",
              "The system shall allow a registered user to join a group by accepting a valid invitation; an email invitation shall be accepted only by the account with the invited email address, and no invitation shall be accepted once the group has 50 members."),
    "FR-06": ("Modified", "AI-15",
              "The system shall prompt an unregistered or logged-out user who opens an invitation link to register or log in first, and shall then return them only to a relative path inside the application."),
    "FR-10": ("Modified", "AI-26",
              "The system shall allow only the member who created an expense, or the group organizer, to delete that expense, checked on the server for every delete request; an expense whose payer or participants include a former member shall not be deleted."),
    "FR-16": ("Modified", "AI-28",
              "The system shall allow a member to leave a group, provided their balance in that group is settled (zero); the organizer shall not leave while other members remain in the group."),
    "FR-17": ("Modified", "AI-34",
              "The system shall restrict access to group data (expenses, balances, membership, settlement payments, audit trail and invitations) to logged-in members of that group, checking membership on the server for every request that contains a group, expense, settlement or invitation identifier, answering a non-member with the same 'not found' response as for a non-existent item, and denying the request if the check itself fails."),
    "FR-19": ("Modified", "AI-29, AI-30",
              "The system shall maintain an append-only audit trail of every addition, edit and deletion of expenses and settlement payments and of every membership and invitation change (join, leave, removal, invitation created or revoked), recording who made the change, when, and the previous and new values; no user shall be able to edit or delete audit entries, and every member of the group shall be able to view the group's audit trail."),
    "FR-20": ("Modified", "AI-06, AI-07, AI-08",
              "The system shall allow a user to reset a forgotten password via an emailed link built from the configured base URL; the reset request shall give the same response whether or not the email is registered; the token shall have at least 256 bits from a cryptographically secure generator, be stored only as a hash, be single-use and expire after 30 minutes; at most 3 reset requests per email address per hour shall be sent; a successful reset shall end the user's other sessions, clear any lockout and notify the user by email."),
    "FR-21": ("Modified", "AI-16, AI-17",
              "The system shall validate expense input so that the amount is positive, has at most two decimal places and is at most 1,000,000.00; the description has 1 to 500 characters; the date is a real calendar date between 10 years before and 1 day after today; the participant list is non-empty without duplicates; and the payer and every participant are current members of the group."),
    "FR-22": ("Modified", "AI-22, AI-23, AI-24",
              "The system shall allow a group member to record a settlement payment that they made to, or received from, another current member of the group (amount positive, at most two decimals, at most 1,000,000.00, counterparty not themselves), and shall update the group balances accordingly; settlement payments cannot be edited; one may be deleted only by the member who recorded it, its recipient, or the group organizer."),
    "FR-24": ("Modified", "AI-21",
              "The system shall allow any member of a group to export that group's expense history and settlement payments as a CSV file in which every cell starting with =, +, -, @, a tab or a carriage return is prefixed with a single quote."),
    "FR-27": ("Added", "AI-04, AI-06",
              "The system shall allow a logged-in user to change their password only after re-entering the current password; a successful change shall end the user's other sessions and notify the user by email."),
    "NFR-05": ("Modified", "AI-27",
               "(Reliability) The system shall keep expense and balance calculations consistent after concurrent edits: each expense carries a version number, an edit or delete based on an outdated version shall be rejected with a conflict message, and all members viewing a group after the same set of changes shall see identical balances."),
    "NFR-07": ("Modified", "AI-37",
               "(Security) The system shall store user passwords using Argon2id with a unique salt per password and at least 19 MiB of memory, 2 iterations and parallelism 1."),
    "NFR-08": ("Modified", "AI-35, AI-36",
               "(Security) When deployed, the system shall accept only HTTPS with TLS 1.2 or later, redirect plain HTTP to HTTPS, and send Strict-Transport-Security with a max-age of at least one year; on every response it shall send X-Content-Type-Options: nosniff and a Content-Security-Policy with frame-ancestors 'none'."),
    "NFR-14": ("Modified", "AI-38",
               "(Reliability, data durability) The system shall back up group and expense data at least once every 24 hours and retain each backup for at least 30 days; the database file shall be readable and writable only by the application's operating-system account."),
    "NFR-19": ("Modified", "AI-41, AI-42",
               "(Privacy) The system shall collect only the personal data needed for its functions (display name, email address, group and expense data), shall not share personal or expense data with third parties, shall show other group members only a member's display name and never their email address, and shall state in a privacy notice which data is collected and why."),
    "NFR-20": ("Modified", "AI-45, AI-46",
               "(Security) The system shall limit login, registration, password-reset and invitation-acceptance attempts to 10 per IP address per 15 minutes each, shall lock an account for 15 minutes after 5 consecutive failed logins (cleared by a successful password reset, with the owner notified by email), and shall show the same generic error message for a wrong email or a wrong password."),
    "NFR-21": ("Modified", "AI-31, AI-32",
               "(Security) The system shall log security events (successful and failed logins, lockouts, password resets and changes, access-control denials, invitation acceptance, member removal and data export) as structured JSON with time, user ID if known, and IP address, and shall never log passwords, reset or invitation tokens, or session identifiers."),
    "NFR-22": ("Modified", "AI-47",
               "(Security) The system shall use random version-4 UUIDs for users, groups, expenses, settlement payments and invitations in URLs and requests."),
    "NFR-23": ("Added", "AI-09",
               "(Security) The system shall protect every state-changing request with a per-session anti-CSRF token checked on the server, and shall never change state in response to a GET request."),
    "NFR-24": ("Added", "AI-43, AI-44",
               "(Availability) The system shall limit each client to 300 requests per minute, answering HTTP 429 above the limit, and shall reject request bodies larger than 100 KB (receipt uploads: 2 MB)."),
    "NFR-25": ("Added", "AI-14, AI-18",
               "(Security) The system shall HTML-encode all user-supplied content according to its output context, send a Content-Security-Policy that blocks inline scripts, and send Referrer-Policy: no-referrer."),
    "NFR-26": ("Added", "AI-19",
               "(Security) The system shall access the database only through parameterized queries and never build SQL by concatenating user input."),
    "NFR-27": ("Added", "AI-20",
               "(Security) The system shall take the creator, group, organizer and timestamps of every new or changed group, expense, settlement payment and invitation from the session and route, and shall accept only an explicit allow-list of fields from each request."),
    "NFR-28": ("Added", "AI-33",
               "(Security) The system shall show users generic error pages without stack traces, SQL or framework details, and shall not send an X-Powered-By header."),
    "NFR-29": ("Added", "AI-48",
               "(Security) The system shall be released only with dependencies that show no known high or critical vulnerabilities in 'npm audit', with versions pinned in a lock file."),
}

ORDER_C = [f"FR-{i:02d}" for i in range(1, 28)] + [f"NFR-{i:02d}" for i in range(1, 30) if i != 13]


def _sr_c():
    b = {r["id"]: r for r in SR_B}
    out = []
    for rid in ORDER_C:
        if rid in SR_C_CHANGES:
            change, src, text = SR_C_CHANGES[rid]
            source = ("AI review " + src) if change == "Added" else b[rid]["source"] + "; AI review " + src
            out.append({"id": rid, "text": text, "status": change, "source": source})
        else:
            out.append({"id": rid, "text": b[rid]["text"], "status": "Unchanged", "source": b[rid]["source"]})
    return out


SR_C = _sr_c()


# ---------------------------------------------------------------- SR-D (D4, STRIDE) = final set, frozen for D5-D7
SR_D_CHANGES = {
    "FR-28": ("Added", "T-07, T-12",
              "The system shall allow a member to attach one receipt image (PNG or JPEG, at most 2 MB) to an expense; the file type shall be checked from the file content, the file shall be stored outside the web root under a server-generated name, and it shall be served only to members of the expense's group.",
              "STRIDE on the receipt store found that uploads were covered only by a size limit (NFR-24): a disguised HTML/SVG file (tampering, T-07) or a guessed receipt URL (disclosure, T-12) were not addressed."),
    "NFR-30": ("Added", "T-13",
               "(Security) The system shall keep secrets (the session secret and any future API keys) out of the source code and out of Git, in a git-ignored .env file; the repository shall contain only a .env.example with placeholder values, and the application shall refuse to start without a secret of at least 256 bits.",
               "FR-02 says the secret comes from configuration but not where that configuration lives; a committed secret would let anyone forge session cookies (T-13)."),
}

ORDER_D = [f"FR-{i:02d}" for i in range(1, 29)] + [f"NFR-{i:02d}" for i in range(1, 31) if i != 13]


def _sr_d():
    c = {r["id"]: r for r in SR_C}
    out = []
    for rid in ORDER_D:
        if rid in SR_D_CHANGES:
            out.append({"id": rid, "text": SR_D_CHANGES[rid][2], "status": "Added", "source": "STRIDE " + SR_D_CHANGES[rid][1]})
        else:
            out.append(dict(c[rid]))
    return out


SR_D = _sr_d()
