"""
demo.py - ask ONE question to both Traditional RAG and GraphRAG and print the evidence and answers.

Usage (from the project folder):
    .venv/bin/python rag/demo.py "Who directs TWISC@NTUST?"      # any question
    .venv/bin/python rag/demo.py --q 3                           # evaluation question Q3 (1-5, 6 = spare)
    .venv/bin/python rag/demo.py --q 5 --only graph              # only GraphRAG
    .venv/bin/python rag/demo.py --list                          # show the evaluation questions
"""
import argparse
import re
import sys
import textwrap
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from questions import QUESTIONS  # noqa: E402
from text_rag import TextRAG  # noqa: E402
from graphrag import GraphRAG  # noqa: E402
import llm  # noqa: E402

W = 100


def wrap(text, indent="    "):
    return "\n".join(textwrap.fill(line, W, initial_indent=indent, subsequent_indent=indent)
                     for line in str(text).splitlines() if line.strip())


def show_text_rag(q):
    r = TextRAG().answer(q)
    print("=" * W + "\n[A] TRADITIONAL RAG  (TF-IDF vector search over text chunks)\n" + "=" * W)
    print("Retrieved chunks (top 3):")
    for h in r["evidence"]:
        print(f"  * {h['id']}  cosine={h['score']:.3f}")
        print(wrap(h["text"][:400] + (" ..." if len(h["text"]) > 400 else ""), "      "))
    print("Answer (best-matching sentences, copied from the chunks):")
    print(wrap(r["answer"]))
    return r


def show_graphrag(q):
    g = GraphRAG()
    r = g.answer(q)
    print("=" * W + "\n[B] GRAPHRAG  (ontology-guided knowledge graph)\n" + "=" * W)
    print("Step 1 - entity linking:")
    for eid, text, how in r["linking"]["entities"]:
        print(f"    '{text}' -> {eid} [{g.G.nodes[eid]['cls']}]  ({how})")
    if not r["linking"]["entities"]:
        print("    (no KG entity found in the question)")
    print(f"    class words -> {r['linking']['classes']}")
    print(f"Step 2 - relations to follow: {', '.join(r['relations']) or '(none)'}")
    print(f"         question pattern: {r['pattern']}")
    print(f"Step 3 - retrieved subgraph: {r['subgraph'][0]} nodes, {r['subgraph'][1]} edges (k={4} hops)")
    print("Step 4 - path(s) walked in the graph:")
    for ids in r["path_ids"]:
        print("    " + " ".join(ids))
    print("         evidence triples (source file, method):")
    for t in r["evidence"]:
        rule = f", rule {t['rule']}" if t["rule"] else ""
        print(f"    ({t['s']}) {t['s_name']}  --{t['p']}-->  ({t['o']}) {t['o_name']}   [{t['source']}; {t['method']}{rule}]")
    print("Step 5 - answer:")
    print(wrap(r["answer"]))
    return r


def main():
    ap = argparse.ArgumentParser(description="Traditional RAG vs GraphRAG on one question")
    ap.add_argument("question", nargs="*", help="question text (English)")
    ap.add_argument("--q", type=int, help="evaluation question number: 1-5, 6 = spare")
    ap.add_argument("--only", choices=["text", "graph"], help="run only one method")
    ap.add_argument("--list", action="store_true", help="list the evaluation questions")
    a = ap.parse_args()
    if a.list:
        for i, q in enumerate(QUESTIONS, 1):
            print(f"--q {i}  [{q['id']}, {q['hops']}]  {q['text']}")
        return
    if a.q:
        item = QUESTIONS[a.q - 1]
        q = item["text"]
    else:
        q = " ".join(a.question)
        item = None
    if not q:
        ap.error("give a question in quotes, or --q N")
    print("\nQUESTION: " + q + (f"   [{item['id']}, {item['hops']}]" if item else "") + "\n")
    results = {}
    if a.only != "graph":
        results["text"] = show_text_rag(q)
        print()
    if a.only != "text":
        results["graph"] = show_graphrag(q)
    if item:
        print("\nKey-fact check (simple string match):")
        for k, r in results.items():
            hits = [bool(re.search(p, r["answer"])) for p in item["keys"]]
            print(f"    {r['method']}: {sum(hits)}/{len(hits)} key facts found")
    if llm.available() and "graph" in results:
        ev = [f"{t['s_name']} {t['p']} {t['o_name']} [{t['source']}]" for t in results["graph"]["evidence"]]
        print("\n[optional] Claude answer written only from the GraphRAG evidence:")
        print(wrap(llm.generate(q, ev)))
    else:
        print("\n(optional LLM step not run: set ANTHROPIC_API_KEY and install 'anthropic' to enable it)")


if __name__ == "__main__":
    main()
