# Assignment_1 - draft answers (based on the verified hotspot list in data/tour.txt)

Graph (directed hotspots):
R1->R2; R2->R1, R2->R3; R3->R2, R3->R4, R3->R5; R4->R3, R4->R5; R5->R3, R5->R4

1. Farthest room from the start (R1, IA Building entrance): R4 (lab) and R5 (meeting room), both 3 clicks away
   (R1 -> R2 -> R3 -> R4 or R5).
2. Dead ends: none. Every room has at least one hotspot out, and every hotspot has a way back.
3. A thing in several rooms: not found yet among the 6 tags. TWISC / information security appears in
   R3 (plaque + video), R4 (TACC website) and R5 (information security policy PDF), so "cybersecurity /
   TWISC" is a topic that links three rooms (confirm when drawing the graph).
4. Improvement idea: the Web tag in R4 opens blank (the site likely blocks embedding), and R1 only links to
   R2. Add a hotspot from R1 straight to the lab entrance, and change the Web tag to open in a new tab.
