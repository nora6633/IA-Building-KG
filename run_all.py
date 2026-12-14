"""
run_all.py - runs the whole pipeline in order, offline.

    python run_all.py            (use the project's .venv: .venv/bin/python run_all.py)

Each step is a separate script, so any step can also be run on its own.
Steps are added phase by phase; only steps whose script exists are run.
"""
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent

STEPS = [
    # (phase, description, script)
    ("1", "Build ontology (ontology.json, ontology.ttl, tables in ontology.md)", "ontology/build_ontology.py"),
    ("1", "Draw ontology diagram", "ontology/draw_ontology.py"),
    ("1", "Rules: worked examples, constraint tests, owlrl cross-check", "ontology/reasoner.py"),
    ("2", "Build knowledge graph", "kg/build_kg.py"),
    ("2", "Example queries + check Q1-Q5 expected answers", "kg/queries.py"),
    ("2", "VR tour figure + Assignment 1 re-check", "kg/draw_tour.py"),
    ("3", "RAG vs GraphRAG on the 5 questions", "rag/compare.py"),
    ("4", "Graph ML: centrality and communities", "graphml/analyze.py"),
    ("5", "Pipeline diagram for the slides", "figures/draw_architecture.py"),
]


def main():
    for phase, desc, script in STEPS:
        path = ROOT / script
        if not path.exists():
            print(f"\n--- [phase {phase}] {desc}: {script} not written yet, skipped", flush=True)
            continue
        print(f"\n=== [phase {phase}] {desc}  ({script})", flush=True)
        # PYTHONHASHSEED=0: set iteration order is the same on every run (the scripts also sort their outputs)
        result = subprocess.run([sys.executable, str(path)], cwd=ROOT, env={**os.environ, "PYTHONHASHSEED": "0"})
        if result.returncode != 0:
            sys.exit(f"!!! step failed: {script}")
    print("\nAll available steps finished.")


if __name__ == "__main__":
    main()
