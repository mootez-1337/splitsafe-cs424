"""D3 Part 1: attacker-persona research data. All sources opened on 2026-12-03."""

SOURCES = [
    ("S1", "OWASP (community attack description)", "https://owasp.org/www-community/attacks/Credential_stuffing",
     "Defines credential stuffing: automated testing of leaked username/password pairs. Basis for the external attacker AP1 and for login throttling."),
    ("S2", "News report of an incident (BleepingComputer, Jan 2023)", "https://www.bleepingcomputer.com/news/security/paypal-accounts-breached-in-large-scale-credential-stuffing-attack/",
     "Real credential-stuffing incident against a payment app (about 35,000 PayPal accounts, Dec 2022). Shows scale and what an attacker reaches in a money app."),
    ("S3", "OWASP API Security Top 10 2023 (API1: BOLA)", "https://owasp.org/API-Security/editions/2023/en/0xa1-broken-object-level-authorization/",
     "Explains how attackers change object IDs in requests to read other users' objects. Basis for the authenticated attacker AP2."),
    ("S4", "Incident report (KrebsOnSecurity, May 2019)", "https://krebsonsecurity.com/2019/05/first-american-financial-corp-leaked-hundreds-of-millions-of-title-insurance-records/",
     "First American: changing one digit of a document link exposed about 885 million financial records. Shows the effect of sequential IDs without checks."),
    ("S5", "Vulnerability write-up (HackMD, SplitPro expense-splitting app)", "https://hackmd.io/@hieund/splitpro-trpc-idor-user-expense-disclosure",
     "IDOR in an open-source app very close to SplitSafe: a logged-in user increments a numeric userId to read every user's email and profile."),
    ("S6", "News report (SecurityWeek, June 2019)", "https://www.securityweek.com/researcher-scrapes-and-posts-7-million-venmo-transactions",
     "7 million Venmo payments scraped through an API because they were public by default. Shows that payment/expense data is worth harvesting."),
    ("S7", "OWASP Top 10 2021 (A01 Broken Access Control)", "https://owasp.org/Top10/A01_2021-Broken_Access_Control/",
     "Broken access control is the top web risk; describes URL and request tampering and recommends deny by default and rate limiting."),
]

FACTOIDS = [
    ("F1", "Credential stuffing is done with automated tools that try stolen username/password pairs on many websites.", "S1"),
    ("F2", "It works because many people reuse the same email and password on several sites.", "S1"),
    ("F3", "OWASP names multi-factor authentication as the primary countermeasure to credential stuffing.", "S1"),
    ("F4", "In December 2022 attackers got into about 35,000 PayPal accounts in three days using reused credentials; PayPal's own systems were not breached.", "S2"),
    ("F5", "The accessed PayPal accounts exposed names, addresses, dates of birth and tax identification numbers.", "S2"),
    ("F6", "In BOLA attacks the attacker changes the object ID sent in a request; IDs may be sequential integers, UUIDs or strings. OWASP rates it widespread and easy to exploit.", "S3"),
    ("F7", "OWASP says every endpoint that receives an object ID must check object-level authorization, and recommends random, unpredictable IDs.", "S3"),
    ("F8", "At First American, changing a single digit in a document link showed other customers' documents with no login; about 885 million files were exposed.", "S4"),
    ("F9", "In SplitPro, an expense-splitting app, a logged-in user could increment a sequential userId to read every user's email address and profile.", "S5"),
    ("F10", "The SplitPro write-up recommends binding every object read to the caller's group membership or balance relationship and returning only needed fields.", "S5"),
    ("F11", "A student scraped more than 7 million Venmo payments through the developer API because transactions were public by default.", "S6"),
    ("F12", "Scraped payment data is described as valuable to attackers doing reconnaissance (OSINT).", "S6"),
    ("F13", "Broken access control is the most common web risk; attackers modify URL parameters or API requests to view or edit someone else's data.", "S7"),
    ("F14", "OWASP recommends deny by default and rate limiting to reduce the harm from automated attack tools.", "S7"),
]

GROUPS = [
    ("C1 How do outsiders get into accounts?", "F1, F2", "AP1"),
    ("C2 How big and fast can an automated attack be?", "F4, F11", "AP1"),
    ("C3 How do logged-in users reach data that is not theirs?", "F6, F8, F9, F13", "AP2"),
    ("C4 What is worth stealing from a money app?", "F5, F12", "both"),
    ("C5 Which defences do the sources say work?", "F3, F7, F10, F14", "both"),
]

GROUPING_NOTES = (
    "F11 (Venmo scraping) was first placed in C4 because it is about valuable payment data, then moved to C2 because "
    "its main point is scale through automation. F8 (First American) was kept in C3 although that attacker was not "
    "logged in: the technique, changing an ID in a link, is exactly AP2's. An early group 'Who are the attackers?' was "
    "discarded because no source names a typical attacker profile; the personas are built from behaviour instead. "
    "Defence factoids were kept together in C5 so they could feed the requirement changes."
)

CLAIMS = [
    ("AP1", "A", "Uses automated tools and leaked credential lists rather than guessing passwords by hand.", "F1, F4",
     "If thousands of accounts can be tried in days, automation is the cheapest route.", "Unless the site limits attempts or needs a second factor.", "Usually", "Activities, skills"),
    ("AP1", "B", "Is after money and personal data in general, not a specific victim.", "F5, F12",
     "Payment and identity data can be sold or reused for scams.", "A small group-expense app holds less money than PayPal, so it may be lower priority.", "Presumably", "Motivation"),
    ("AP1", "C", "Moves on when a site resists: succeeds mostly where passwords are reused and nothing slows the attack.", "F2, F3, F14",
     "The attack is a numbers game; hardened sites lower the payoff.", "A targeted attacker might persist against one valuable account.", "Possibly", "Attitudes"),
    ("AP2", "A", "Changes group, expense or user IDs in URLs and requests to reach other groups' data.", "F6, F9, F13",
     "The same technique worked in a real expense-splitting app and is rated easy.", "Unless the server checks membership on every request.", "Usually", "Activities"),
    ("AP2", "B", "Needs only a normal account and a browser; no special tools or skills.", "F6, F8",
     "Editing a number in a link requires no expertise.", "Random IDs make blind guessing much harder.", "Usually", "Aptitudes, skills"),
    ("AP2", "C", "Wants to gain inside the app: see other people's data or change what they owe.", "F9, F12, F13",
     "Access to others' records and the ability to edit them give a direct personal or financial benefit.", "Most group members are honest; the persona describes the minority who are curious or greedy.", "Possibly", "Motivation"),
]

NARRATIVES = (
    "AP1 does not know SplitSafe's users. They buy or download combo lists from earlier breaches and run them through "
    "an automated tool against any login form that does not slow them down. They expect most attempts to fail and only "
    "need the few people who reused a password. Once in, they look for personal and payment details. If a site blocks "
    "repeated attempts they move on to an easier one.",
    "AP2 is a legitimate member of one SplitSafe group, for example a flatmate. They know how the app works and notice "
    "that URLs contain IDs. Out of curiosity or for gain they change those IDs to look at other groups, other members' "
    "details, or to edit an expense they did not create so that they owe less. They need nothing but their own account "
    "and a browser.",
)

PERSONAS = [
    {
        "Attacker name / type": "AP1: external credential stuffer (opportunistic, automated)",
        "Motivation / goal": "Take over as many accounts as possible to obtain personal data (names, emails) and money-related information that can be resold or used for scams (F5, F12).",
        "Capabilities / knowledge": "Uses leaked combo lists and automated login tools, can rotate IP addresses; basic web knowledge, no knowledge of SplitSafe internals (F1, F4).",
        "Access level": "External, unauthenticated. After a successful login: authenticated user with the victim's rights.",
        "Target asset(s)": "User accounts and credentials (D1), session cookies, personal summary and group data of the victim (D2 to D7).",
        "Constraints / limitations": "Only succeeds against reused passwords; slowed by rate limits, lockout and MFA (F2, F3, F14); no access to the server.",
        "Likely attack surface": "POST /login, POST /register (account enumeration), POST /forgot-password, session cookie handling.",
    },
    {
        "Attacker name / type": "AP2: curious or greedy group member (authenticated insider of one group)",
        "Motivation / goal": "See other groups' or members' data out of curiosity, or reduce what they owe by changing expenses or settlement payments (F9, F13).",
        "Capabilities / knowledge": "Ordinary user with a browser and its developer tools; can edit URLs, form fields and requests; knows how the app works from normal use (F6, F8).",
        "Access level": "Authenticated user (member of at least one group, possibly organizer of their own group).",
        "Target asset(s)": "Other groups' expenses, balances and membership (D2 to D7), other users' emails (D1), expenses they did not create (D4), invitations (D6).",
        "Constraints / limitations": "Cannot reach the server or database directly; blocked if the server checks membership and ownership on every request and IDs are random (F7, F10).",
        "Likely attack surface": "GET /groups/:id, /expenses/:id/edit and delete, settlement routes, invitation links, hidden form fields (payer, creator, group).",
    },
]

MISUSE = [
    ("MS-01", "AP1", "Public login form; a leaked email/password list.",
     "Runs an automated tool that tries thousands of leaked pairs against POST /login until some succeed, then logs in as the victims.",
     "User accounts (D1), victims' group data (D2 to D7).",
     "Account takeover; disclosure of victims' groups, balances and members' emails; attacker can record false settlement payments in the victim's name."),
    ("MS-02", "AP2", "Logged in as a member of group A; URLs contain a group ID.",
     "Changes the group ID in /groups/:id (and expense IDs in /expenses/:id) to IDs of groups they are not in.",
     "Other groups' expenses, balances and member emails (D2 to D5).",
     "Confidentiality breach across groups (IDOR/BOLA), as in SplitPro (F9)."),
    ("MS-03", "AP2", "Member of a group with expenses created by others.",
     "Sends an edit or delete request for an expense they did not create, or adds hidden fields (createdById, groupId, payerId) to their own edit request.",
     "Expenses and shares (D4, D5), balances.",
     "Integrity: debts shifted to other members; balances no longer trustworthy."),
    ("MS-04", "AP2", "Has seen one invitation link.",
     "Guesses or modifies invitation tokens to join groups they were not invited to, or reuses an old link.",
     "Invitations (D6), group membership (D3).",
     "Unauthorized membership, giving full read access to a group."),
    ("MS-05", "AP1", "Public password-reset form.",
     "Submits many emails to the reset form to learn which ones have accounts, then focuses stuffing on them; tries to reuse or guess reset tokens.",
     "Account existence (D1), reset tokens.",
     "Account enumeration; account takeover if tokens are weak or long-lived."),
]
