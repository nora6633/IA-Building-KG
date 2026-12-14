"""
text_rag.py - TRADITIONAL RAG baseline: text chunks + TF-IDF vector search + extractive answer.

1. Corpus = the raw text of the data files (the same files the KG is built from).
2. Chunking: consecutive lines are grouped into chunks of about CHUNK_WORDS words,
   with a 1-line overlap; a very long line is cut at '; ' or '. '.
3. Retrieval: TF-IDF vectors (scikit-learn), cosine similarity, top-k chunks.
4. Answer: the k sentences (inside the retrieved chunks) most similar to the question.
   No reasoning, no counting: this is what plain vector search can do on its own.
"""
import re
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
CHUNK_WORDS = 60
# The same inputs the KG uses; the grading rubric and the assignment draft are not domain data.
FILES = sorted((DATA / "sources").glob("*.txt")) + [DATA / "floor_plan.csv", DATA / "floor_plan_NOTE.txt",
                                                    DATA / "tour.txt", DATA / "tour_url.txt"]
FILES = [f for f in FILES if f.name != "README.txt"]


# sentence end = '. ' or '; ' but NOT after abbreviations such as 'Dept.', 'Sec.', 'ext.', 'No.', 'Rd.'
SENT_END = r"(?<!Dept\.)(?<!Sec\.)(?<!ext\.)(?<!No\.)(?<!Rd\.)(?<=[.;])\s+"


def split_long(line, limit=CHUNK_WORDS):
    if len(line.split()) <= limit:
        return [line]
    parts = re.split(SENT_END, line)
    out, cur = [], ""
    for p in parts:
        if cur and len((cur + " " + p).split()) > limit:
            out.append(cur)
            cur = p
        else:
            cur = (cur + " " + p).strip()
    return out + ([cur] if cur else [])


def make_chunks():
    chunks = []
    for f in FILES:
        lines = []
        for raw in f.read_text().splitlines():
            raw = raw.strip()
            if raw:
                lines.extend(split_long(raw.replace(",", ", ") if f.suffix == ".csv" else raw))
        i = 0
        while i < len(lines):
            j, words = i, 0
            while j < len(lines) and (words == 0 or words + len(lines[j].split()) <= CHUNK_WORDS):
                words += len(lines[j].split())
                j += 1
            chunks.append({"id": f"{f.name}#{len(chunks)}", "source": f.name, "text": "\n".join(lines[i:j])})
            i = j - 1 if j - i > 1 else j          # 1-line overlap
    return chunks


class TextRAG:
    def __init__(self, k=3):
        self.k = k
        self.chunks = make_chunks()
        self.vec = TfidfVectorizer(ngram_range=(1, 2), stop_words="english", sublinear_tf=True)
        self.matrix = self.vec.fit_transform([c["text"] for c in self.chunks])

    def retrieve(self, question):
        sims = cosine_similarity(self.vec.transform([question]), self.matrix)[0]
        top = sims.argsort()[::-1][: self.k]
        return [dict(self.chunks[i], score=float(sims[i])) for i in top]

    def answer(self, question, n_sentences=3):   # 3 = same as top-k chunks (with 2, Q4 misses the CIC sentence)
        hits = self.retrieve(question)
        sents = []
        for h in hits:
            for line in h["text"].splitlines():
                for s in re.split(SENT_END, line):
                    if len(s.split()) >= 3 and (s, h["source"]) not in sents:   # overlap -> no duplicates
                        sents.append((s, h["source"]))
        sv = self.vec.transform([s for s, _ in sents])
        sims = cosine_similarity(self.vec.transform([question]), sv)[0]
        best = sims.argsort()[::-1][:n_sentences]
        answer = " ... ".join(f"{sents[i][0]} [{sents[i][1]}]" for i in sorted(best))
        return {"method": "Traditional RAG (TF-IDF)", "evidence": hits, "answer": answer}


if __name__ == "__main__":
    import sys
    r = TextRAG().answer(" ".join(sys.argv[1:]) or "Who is the director of TWISC@NTUST?")
    for h in r["evidence"]:
        print(f"--- {h['id']} (score {h['score']:.3f})\n{h['text']}\n")
    print("ANSWER:", r["answer"])
