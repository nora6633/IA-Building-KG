"""
compare.py - runs Traditional RAG and GraphRAG on the SAME questions and writes rag/comparison.md
(+ rag/comparison.json with the raw outputs).

The answers, evidence, paths and key-fact checks are produced by the code on every run.
The 'Better' and 'Why' texts (JUDGMENT below) were written by hand after reading the outputs; the script
warns if a new run contradicts them (key-fact coverage turns around), so they cannot silently go stale.

Run:  .venv/bin/python rag/compare.py
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from questions import QUESTIONS  # noqa: E402
from text_rag import TextRAG  # noqa: E402
from graphrag import GraphRAG  # noqa: E402

HERE = Path(__file__).resolve().parent

JUDGMENT = {
    "Q1": ("GraphRAG",
           "The retrieved chunk does contain the director line, but the extractive step did not pick it: the heading "
           "'Center Director' and the line with the name are two separate lines, so no single sentence matches "
           "'directs + department + university', and TF-IDF prefers lines that share the words 'affiliated' and "
           "'TWISC@NTUST'. The KG has an explicit `directs` edge, and the university comes from rule R3 "
           "(memberOf + subOrganizationOf => affiliatedWith), which no text line states."),
    "Q2": ("GraphRAG",
           "Traditional RAG retrieves the right member list but cannot count: the 14 members are spread over several "
           "chunks and the answer is just 3 copied lines. GraphRAG follows `hasMember` (inverse of memberOf, rule R2), "
           "groups by `memberOf` -> Department and counts; the class hierarchy also gives the professor ranks."),
    "Q3": ("GraphRAG",
           "Multi-hop across two files. RAG retrieves both relevant chunks, but the answer needs a join (TACC project "
           "team -> department -> TWISC@NTUST members) and a count, which sentence extraction cannot do. The join works in "
           "the KG only because entity resolution merged 'NTUST, Dept. of Information Management' (tacc_index.txt) and "
           "'Dept. of Information Management, NTUST' (twisc_ntust_members.txt) into one node. Caveat: `fundedBy` is a "
           "rule-based link (the funder is not named directly in the data)."),
    "Q4": ("Tie (traditional RAG is as good)",
           "Both answers are correct. The answer is written in one sentence of one document, so vector search finds it "
           "(top chunk) and quotes the original wording without any hand-made mapping. GraphRAG adds the rule numbers "
           "(2, 13) and the reviewing committee, but the unit -> rule-number links are a MANUAL MAPPING, i.e. structure a "
           "person added. Note: with 2 extracted sentences instead of 3, traditional RAG drops the Computer and "
           "Information Center sentence, so its result is sensitive to this setting."),
    "Q5": ("GraphRAG",
           "Multi-hop across the VR tour and the policy, plus a shortest path. The hotspots are separate lines in "
           "tour.txt, so text search cannot count clicks; RAG returns the tour header and a note about the PDF. GraphRAG "
           "goes Topic Backup <- rule 13 -> policy <- tag T5 -> room R5 and runs a shortest path over `leadsTo` "
           "(R1 -> R2 -> R3 -> R5 = 3 clicks)."),
    "Spare": ("GraphRAG",
              "'Cybersecurity unit' and 'shares that floor' are not words in the floor-plan rows ('2F, 臺灣資安科技研究中心, "
              "Taiwan Academic Cybersecurity Center'), so TF-IDF retrieves the wrong lines. In the KG both units have "
              "`locatedIn IA_2F`, so the answer is one hop out and one hop back."),
}


# Notes where the simple string check is misleading (shown next to the score in comparison.md).
CHECK_NOTES = {
    "Q1": ("loose string match: the only hit is 'NTUST' inside the word 'TWISC@NTUST'; the RAG answer does NOT "
           "contain the director's name, so in substance it does not answer the question"),
}


def coverage(item, answer):
    return sum(bool(re.search(k, answer)) for k in item["keys"]), len(item["keys"])


def note(item):
    n = CHECK_NOTES.get(item["id"])
    return f" *(note: {n})*" if n else ""


def cell(text, limit=None):
    text = str(text)
    if limit and len(text) > limit:
        text = text[:limit].rsplit(" ", 1)[0] + " ..."
    return text.replace("|", "&#124;").replace("\n", "<br>")


def main():
    trag, grag = TextRAG(), GraphRAG()
    rows, raw = [], []
    for item in QUESTIONS:
        t = trag.answer(item["text"])
        g = grag.answer(item["text"])
        ct, cg = coverage(item, t["answer"]), coverage(item, g["answer"])
        better, why = JUDGMENT[item["id"]]
        if (better == "GraphRAG" and ct[0] / ct[1] > cg[0] / cg[1]) or (better.startswith("Tie") and ct[0] < cg[0] - 1):
            print(f"WARNING {item['id']}: key-fact coverage no longer supports the written judgment '{better}'")
        rows.append((item, t, g, ct, cg, better, why))
        raw.append({"id": item["id"], "question": item["text"], "text_rag": t, "graphrag": {k: v for k, v in g.items()}})
        print(f"{item['id']:<6} RAG {ct[0]}/{ct[1]}  GraphRAG {cg[0]}/{cg[1]}  -> {better}")

    md = ["# Traditional RAG vs GraphRAG on the same questions", "",
          "Generated by `rag/compare.py` (answers, evidence and checks come from the code; the *Better* and *Why* "
          "columns were written by hand after reading the outputs). Re-run any single question with "
          "`.venv/bin/python rag/demo.py --q N`.", "",
          "**Setup.** Both methods use the same files in `data/` and run offline.",
          "* **Traditional RAG**: the text is split into 58 chunks of about 60 words (1-line overlap); TF-IDF vectors "
          "(scikit-learn, 1-2 grams); top-3 chunks by cosine similarity; the answer is the 3 sentences of those chunks "
          "most similar to the question (extractive; no counting or reasoning).",
          "* **GraphRAG**: entity linking with the alias table + fuzzy match -> relations chosen from the ontology by "
          "question words -> k-hop subgraph (k = 4) -> a graph pattern (relation path + class filters, with inferred "
          "edges) -> answer composed from triples, each with its source file.",
          "* *Key facts* = a simple string check for the expected facts (e.g. '8' and '5' for Q2); it is a sanity check, "
          "not an accuracy metric.", "",
          "## Summary", "",
          "| # | Question | Type | Traditional RAG answer | GraphRAG answer | Key facts RAG / Graph | Better | Why |",
          "|---|---|---|---|---|---|---|---|"]
    for item, t, g, ct, cg, better, why in rows:
        md.append(f"| {item['id']} | {cell(item['text'])} | {item['hops']} | {cell(t['answer'], 260)} | "
                  f"{cell(g['answer'], 260)} | {ct[0]}/{ct[1]}{note(item)} / {cg[0]}/{cg[1]} | **{better}** | {cell(why, 220)} |")
    wins = sum(r[5] == "GraphRAG" for r in rows)
    md += ["", f"**Result:** GraphRAG is better on {wins} of {len(rows)} questions, including both multi-hop questions "
           "(Q3, Q5); on Q4, a fact written in one sentence of one document, traditional RAG is as good and needs no "
           "hand-made structure.", ""]

    for item, t, g, ct, cg, better, why in rows:
        ev_t = "<br>".join(f"`{h['id']}` (cosine {h['score']:.3f}): {cell(h['text'], 180)}" for h in t["evidence"])
        link = ", ".join(f"'{x}' -> `{e}`" for e, x, _ in g["linking"]["entities"])
        paths = "<br>".join("`" + " ".join(p) + "`" for p in g["path_ids"]) or "(none)"
        trip = "<br>".join(f"{cell(x['s_name'])} **{x['p']}** {cell(x['o_name'])} *[{x['source']}; {x['method']}"
                           f"{', ' + x['rule'] if x['rule'] else ''}]*" for x in g["evidence"][:12])
        if len(g["evidence"]) > 12:
            trip += f"<br>... {len(g['evidence']) - 12} more triples"
        md += [f"## {item['id']}: {item['text']}", "",
               f"*Type:* {item['hops']}. *Expected answer from:* `{item['source']}`.", "",
               "| | Traditional RAG | GraphRAG |", "|---|---|---|",
               f"| Retrieved evidence | {ev_t} | Linked: {link}<br>Relations followed: {', '.join(g['relations'])}<br>"
               f"Pattern: `{g['pattern']}`; subgraph {g['subgraph'][0]} nodes / {g['subgraph'][1]} edges<br>"
               f"**Path(s):**<br>{paths}<br>**Triples:**<br>{trip} |",
               f"| Answer | {cell(t['answer'])} | {cell(g['answer'])} |",
               f"| Key facts found | {ct[0]}/{ct[1]}{note(item)} | {cg[0]}/{cg[1]} |", "",
               f"**Better:** {better}. **Why:** {why}", ""]

    md += ["## What the ontology and the graph structure contributed", "",
           "* **Entity resolution** (alias table) turns differently written names in different files into one node; "
           "Q3 is only answerable because of it.",
           "* **Inverse and chain rules** add edges no text states: `hasMember` (R2) for Q2/Q3, `affiliatedWith` (R3) "
           "for Q1. Their provenance is kept (method `inferred`, rule id, premise sources).",
           "* **The class hierarchy** filters and groups: 'department' -> `Department`, all professor ranks under "
           "`Professor`, tags of any type under `VRTag`.",
           "* **Explicit relations + graph algorithms** do what sentence extraction cannot: counting (Q2, Q3) and "
           "shortest paths (Q5).",
           "", "## Where traditional RAG is enough, and limits of our GraphRAG", "",
           "* When the answer is written in one sentence (Q4), vector search finds it and keeps the original wording.",
           "* Our GraphRAG answers through a small set of question patterns (who-directs, count-members, project-chain, "
           "policy-roles, tour-path, floor), parameterized by the linked entities; other questions fall back to listing "
           "the most relevant retrieved triples. It cannot answer what is not in the KG (e.g. research interests), and "
           "it says so instead of guessing.",
           "* Some GraphRAG answers rest on rule-based links that a person made (`fundedBy TACC`, the "
           "unit -> policy-rule MANUAL MAPPING); the answer text says so.",
           "* The comparison uses 6 hand-written questions on a small KG; it shows the kinds of questions where each "
           "method works, not a general accuracy number."]
    (HERE / "comparison.md").write_text("\n".join(md) + "\n")
    (HERE / "comparison.json").write_text(json.dumps(raw, ensure_ascii=False, indent=1, default=str))
    print("Wrote rag/comparison.md and rag/comparison.json")


if __name__ == "__main__":
    main()
