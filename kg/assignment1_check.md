# Assignment 1 draft answers, re-checked with code

Source of the draft: `data/assignment1_answers_draft.md`. Graph: the `leadsTo` edges in `kg/kg.graphml`.

| # | Draft answer | Computed from the KG | Verdict |
|---|---|---|---|
| 1 | R4 and R5, 3 clicks (R1 -> R2 -> R3 -> R4 or R5) | farthest = ['R4', 'R5'], 3 clicks; R1 -> R2 -> R3 -> R4; R1 -> R2 -> R3 -> R5 | CORRECT |
| 2 | No dead ends; every hotspot has a way back | dead ends: none; one-way hotspots: none; strongly connected: True | CORRECT |
| 3 | No single thing in several rooms; TWISC/infosec appears in R3 (plaque + video), R4, R5 | things in >1 room: none. R3 video tag talks about: ['Cloudflare outage']; R3 depicts: ['TWISC@NTUST'] | PARTLY WRONG: the R3 video is not about TWISC; only the plaque is |
| 4 | Web tag opens blank; R1 only links to R2 | R1 out-links: ['R2']; T3 status in tour.txt: blank frame | CORRECT (suggestion, not a fact to check) |

Rooms linked through the organization part of the KG (shared neighbor, 1 hop from the things):

* Taiwan Academic Cybersecurity Center (R4) and TWISC@NTUST (R3) both -> IA Building 2F
