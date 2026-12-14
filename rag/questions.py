"""The 5 evaluation questions (+ 1 spare), shared by demo.py and compare.py.

`keys` are regular expressions for the key facts a correct answer must contain. They are used only for a
simple, transparent "key-fact coverage" check of both methods (not an accuracy metric for grading).
"""
QUESTIONS = [
    dict(id="Q1", hops="2-hop (+ rule R3)",
         text="Who directs TWISC@NTUST, and which department and university is the director affiliated with?",
         keys=[r"查士朝", r"Information Management", r"NTUST"], source="twisc_ntust_members.txt"),
    dict(id="Q2", hops="aggregation over members",
         text="How many TWISC@NTUST members belong to the Department of Information Management, "
              "and how many to the Department of Computer Science and Information Engineering?",
         keys=[r"Information Management[^:]*: 8\b|\b8\b members", r"Engineering[^:]*: 5\b|\b5\b members"],
         source="twisc_ntust_members.txt"),
    dict(id="Q3", hops="multi-hop (4 hops, 2 files)",
         text="Which NTUST department is listed among the TACC integrated project teams, "
              "and how many TWISC@NTUST members belong to it?",
         keys=[r"Information Management", r"\b8\b"], source="tacc_index.txt + twisc_ntust_members.txt"),
    dict(id="Q4", hops="1 document (policy roles)",
         text="In the NTUST Information Security Policy, which unit supports technical controls and backups, "
              "and who approves the policy?",
         keys=[r"Computer and Information Center", r"President"], source="ntust_information_security_policy.txt"),
    dict(id="Q5", hops="multi-hop (tour path + tag + policy, 2 files)",
         text="Which VR tour room has a tag for the document that assigns backups to a university unit, "
              "and how many clicks from the entrance does it take to reach it?",
         keys=[r"\bR5\b", r"\b3 clicks\b"], source="tour.txt + ntust_information_security_policy.txt"),
    dict(id="Spare", hops="2-hop (floor)",
         text="On which floor is TWISC@NTUST, and which other cybersecurity unit shares that floor?",
         keys=[r"\b2F\b", r"Taiwan Academic Cybersecurity Center|TACC"], source="floor_plan.csv"),
]
