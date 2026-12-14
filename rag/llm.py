"""
llm.py - OPTIONAL answer generation with Claude. The project works without it.

Runs only if the environment variable ANTHROPIC_API_KEY is set AND the `anthropic` package is installed
(`.venv/bin/pip install anthropic`; not in requirements.txt on purpose, because the default pipeline is offline).
The model sees ONLY the retrieved evidence and must answer from it.
(OPENAI_API_KEY is not supported: this optional step uses the Anthropic SDK only.)
"""
import os

MODEL = "claude-opus-5-5"


def available():
    if not os.environ.get("ANTHROPIC_API_KEY"):
        return False
    try:
        import anthropic  # noqa: F401
    except ImportError:
        return False
    return True


def generate(question, evidence_lines):
    """Return Claude's answer written only from evidence_lines, or None if the step is not available."""
    if not available():
        return None
    import anthropic
    client = anthropic.Anthropic()
    prompt = ("Answer the question using ONLY the evidence below. Cite the source file in brackets after each fact. "
              "If the evidence is not enough, say what is missing. Answer in 1-3 plain English sentences.\n\n"
              "EVIDENCE:\n" + "\n".join(evidence_lines) + f"\n\nQUESTION: {question}")
    try:
        resp = client.beta.messages.create(
            model=MODEL,
            max_tokens=16000,
            output_config={"effort": "low"},
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",                 # if the request is declined, the API retries on a fallback model
            messages=[{"role": "user", "content": prompt}],
        )
    except anthropic.APIConnectionError:
        return "(LLM step skipped: no network connection)"
    except anthropic.APIStatusError as e:
        return f"(LLM step failed: HTTP {e.status_code})"
    if resp.stop_reason == "refusal":
        return "(LLM declined to answer)"
    return "".join(b.text for b in resp.content if b.type == "text").strip()
