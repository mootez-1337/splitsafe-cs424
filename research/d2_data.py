"""D2 secondary data (Track 2): sources, verbatim quotes, manual coding.

Every quote below was copied verbatim from the linked page on 2026-12-03.
Context codes: H = household/roommates, T = trip/holiday/outing, C = couple,
M = mixed (household + trips), U = not stated, D = product documentation.
Theme codes (manual grouping, one primary theme per data point):
  G1 Accuracy and consistent balances
  G2 Control and transparency of changes (who edits, notifications, disputes)
  G3 Friction of recording many expenses (daily limits, volume)
  G4 Trip coordination and settling up at the end
  G5 Data ownership, privacy, export and payments
"""

SOURCES = [
    ("S1", "App store reviews (Apple App Store, Splitwise)",
     "https://apps.apple.com/us/app/splitwise/id458023433",
     "Reviews by roommates, couples and trip groups using the market-leading splitting app; "
     "shows daily entry limits, trust in balances and the need for one person to keep the books."),
    ("S2", "Vendor help-centre article (Splitwise knowledge base)",
     "https://kb.splitwise.com/groups/can-i-prevent-group-members-from-changing-expenses-or-set-permissions",
     "Explains that any member can edit or delete any expense (no organizer or creator rights) "
     "and that change notifications are optional; directly relevant to FR-09, FR-10 and FR-18."),
    ("S3", "Review site (Trustpilot, Splitwise)",
     "https://au.trustpilot.com/review/splitwise.com",
     "Negative and mixed reviews: expenses edited or removed by any member, disputes, "
     "payment problems, distrust of reconciliations, daily limits."),
    ("S4", "App store reviews (Apple App Store, Tricount)",
     "https://apps.apple.com/us/app/tricount/id349866256",
     "Trip and couple users: data loss in the middle of a trip, missing overview/export, "
     "arguments over who paid what."),
    ("S5", "Review site (Trustpilot, Tricount)",
     "https://ca.trustpilot.com/review/tricount.com",
     "Users report wrong totals and balances, members marking things as paid by mistake, "
     "privacy concerns and data export."),
    ("S6", "App store reviews (Apple App Store, Settle Up)",
     "https://apps.apple.com/app/id737534985",
     "Group-trip users describe settling up at the end of a trip and fairness between members."),
    ("S7", "App review aggregator (JustUseApp, Settle Up)",
     "https://justuseapp.com/en/app/737534985/settle-up-group-expenses/reviews",
     "Reviews about members seeing different balances, sync failures and revising "
     "previously recorded payments."),
    ("S8", "Forum thread (Mumsnet, Money matters: \"alternatives to Splitwise\")",
     "https://www.mumsnet.com/talk/money-matters/5484742-alternatives-to-splitwise",
     "Discussion of how friends split holiday and everyday costs, per-day limits and "
     "what features people want from an alternative."),
]

# (id, source, verbatim quote, context, theme)
DATA = [
    ("Q1", "S1", "There is absolutely no reason why a free account should be limited on the number of expenses it can enter per day", "U", "G3"),
    ("Q2", "S1", "There is no trust in the app to perform its basic function", "U", "G1"),
    ("Q3", "S1", "We would happily pay for Pro to easily scan and itemize receipts into our groups and settle up.", "U", "G5"),
    ("Q4", "S1", "my roommates and I need to split a lot of group purchases", "H", "G3"),
    ("Q5", "S1", "it's better if, I, at least get to use it as the family trip bookkeeper", "T", "G4"),
    ("Q6", "S1", "it's not very clear on the charts if the total amount shown is the total of what Both people spent", "C", "G1"),
    ("Q7", "S2", "There are no special permissions based on who originally added the expense or who created the group.", "D", "G2"),
    ("Q8", "S2", "turn on notifications to receive an email and/or mobile notification any time an expense is created, updated, or deleted", "D", "G2"),
    ("Q9", "S3", "Can't add more than 2 expenses a day.", "U", "G3"),
    ("Q10", "S3", "the new limit of only 3 transactions per day is ridiculous", "U", "G3"),
    ("Q11", "S3", "doesn't have a proper way of settling any disputes", "U", "G2"),
    ("Q12", "S3", "expenditures can be Inadvertently edited and removed by any member of the group", "U", "G2"),
    ("Q13", "S3", "One of the group paid us thru Splitwise. DO NOT do that. I still haven't gotten my money.", "U", "G5"),
    ("Q14", "S3", "I don't believe the reconciliations", "U", "G1"),
    ("Q15", "S3", "they limit the daily input to 2 or 3 per user", "T", "G3"),
    ("Q16", "S3", "Splitwise is great for holidays and splitting bills with housemates.", "M", "G4"),
    ("Q17", "S4", "Instead of constantly asking for transfers back and forth.. we just put the details in the tricount.", "U", "G4"),
    ("Q18", "S4", "it completely erased all of the data from a weeklong trip right in the middle of it.", "T", "G4"),
    ("Q19", "S4", "not having an export or big picture view of the expenses is becoming a dealbreaker for me.", "U", "G5"),
    ("Q20", "S4", "My fiancée and I were always fighting about money and who paid for what and who owed who.", "C", "G2"),
    ("Q21", "S5", "Added up the expenses wrong can't believe it, don't use after a trip you will be charged extortionately.", "T", "G1"),
    ("Q22", "S5", "so I checked it in a spreadsheet and they were wrong. Pretty fundamental error.", "U", "G1"),
    ("Q23", "S5", "The balances are not shown correctly, it's not trustable to keep track of expenses", "U", "G1"),
    ("Q24", "S5", "It does not allow to reset the stupid balance sheet where people can mark stuff as paid by mistake", "U", "G2"),
    ("Q25", "S5", "This is just a former app bought by a bank and turned into a massive data harvesting app with one incredibly basic feature", "U", "G5"),
    ("Q26", "S5", "They were able to provide data for all my groups in csv and pdf format.", "U", "G5"),
    ("Q27", "S6", "We used to spend hours obsessing over who owes what at the end of a trip, but it's not an issue anymore.", "T", "G4"),
    ("Q28", "S6", "not having to worry about whether we were kicking in too much or not enough", "T", "G4"),
    ("Q29", "S7", "Had several cases where one or two costs don't get shared across the group - meaning members all see different balances", "U", "G1"),
    ("Q30", "S7", "Only 1 time out of 50 does it actually sync", "U", "G1"),
    ("Q31", "S7", "when trying to sync between an apple and a droid or google phone - not all of the payments or debts settled show up.", "U", "G1"),
    ("Q32", "S7", "Great for making sure no one gets stuck paying the bulk of the bill all the time.", "T", "G4"),
    ("Q33", "S7", "Improvements could be making it easier to make revisions (particularly concerning amounts to previously-documented payments.", "U", "G2"),
    ("Q34", "S8", "I use it for holidays with friends so we can keep a handle on who is spending what", "T", "G4"),
    ("Q35", "S8", "asking for five separate bills when a group go for a cuppa isn't realistic & neither is transferring £4 between us!", "U", "G3"),
    ("Q36", "S8", "Now you can only record two payments a day which is making it unworkable without everyone subscribing", "U", "G3"),
    ("Q37", "S8", "I like being about to list all spending on separate lines so that we can see what it refers to", "U", "G2"),
    ("Q38", "S8", "We sometimes just adjust the initial expense we've each put on, and it still creates the total.", "U", "G2"),
]

THEMES = {
    "G1": "Accuracy and consistent balances",
    "G2": "Control and transparency of changes",
    "G3": "Friction of recording many expenses",
    "G4": "Trip coordination and settling up",
    "G5": "Data ownership, privacy, export and payments",
}
CONTEXTS = {"H": "Household", "T": "Trip/outing", "C": "Couple", "M": "Mixed", "U": "Not stated", "D": "Vendor doc"}
