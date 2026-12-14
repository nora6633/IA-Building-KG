"""export_notes.py - copy the speaker notes (HTML comments in slides.md) into speaker_notes.md for the presenter.
Run: .venv/bin/python slides/export_notes.py"""
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
text = (HERE / "slides.md").read_text().split("\n---\n", 1)[1]           # drop the front matter
out = ["# Speaker notes (generated from slides.md - edit slides.md, not this file)", ""]
for i, slide in enumerate(text.split("\n---\n"), 1):
    title = re.search(r"^#{1,2} (.+)$", slide, re.M)
    notes = [n.strip() for n in re.findall(r"<!--(.*?)-->", slide, re.S) if not n.strip().startswith("_")]
    out += [f"## Slide {i}: {title.group(1) if title else ''}", ""] + notes + [""]
(HERE / "speaker_notes.md").write_text("\n".join(out))
print(f"Wrote slides/speaker_notes.md ({i} slides)")
