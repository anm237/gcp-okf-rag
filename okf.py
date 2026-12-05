"""OKF: answer from a curated Open Knowledge Format bundle.

Gemini reads index.md, picks the concept files it needs, we add the files they
link to, and Gemini answers from those files only.

    python okf.py "Can I get a refund for avocados that are still rock hard?"
"""
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

import yaml
from google import genai
from google.genai import types

PROJECT = os.getenv("GOOGLE_CLOUD_PROJECT", "your-gcp-project-id")
LOCATION = os.getenv("GOOGLE_CLOUD_LOCATION", "global")
MODEL = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")
BUNDLE = Path(__file__).parent / "okf_bundle"

client = genai.Client(vertexai=True, project=PROJECT, location=LOCATION)

RULES = (
    "You are FreshCart's store assistant. Answer ONLY from the policy files given and cite "
    "their paths. If a file is marked STALE, warn the user. If the files don't cover it, say so."
)


def chat(prompt, system=None):
    """One call to Gemini on Vertex AI (uses your gcloud application-default login)."""
    config = types.GenerateContentConfig(system_instruction=system)
    return client.models.generate_content(model=MODEL, contents=prompt, config=config).text.strip()


def load_bundle():
    """{"/policies/ripeness.md": (frontmatter, body), ...} for every concept file."""
    concepts = {}
    for path in BUNDLE.rglob("*.md"):
        if path.name not in ("index.md", "log.md"):  # reserved OKF file names
            _, front, body = path.read_text(encoding="utf-8").split("---", 2)
            concepts["/" + path.relative_to(BUNDLE).as_posix()] = (yaml.safe_load(front), body.strip())
    return concepts


def header(path, meta):
    """Trust and freshness from the OKF v0.2 fields, shown to Gemini above each file."""
    verifiers = [v["by"] for v in meta.get("verified", [])]
    if any(v.startswith("human:") for v in verifiers):
        trust = "human-reviewed"
    else:
        trust = "machine-confirmed" if verifiers else "unverified"
    stale = meta.get("stale_after") and datetime.now(timezone.utc) >= meta["stale_after"]
    return f"=== {path} | trust={trust} | status={meta.get('status', 'stable')}{' | STALE' if stale else ''} ==="


def retrieve(question):
    """Gemini picks files from index.md, then we follow their links one hop."""
    bundle = load_bundle()
    index = (BUNDLE / "index.md").read_text(encoding="utf-8")
    reply = chat(
        f"{index}\n\nQuestion: {question}\n\n"
        "Which file paths from this index are needed? List up to 3 like /policies/x.md, or reply NONE."
    )
    paths = [p for p in dict.fromkeys(re.findall(r"/[\w/-]+\.md", reply)) if p in bundle]
    for p in list(paths):
        links = re.findall(r"\]\((/[\w/-]+\.md)\)", bundle[p][1])
        paths += [link for link in links if link in bundle and link not in paths]
    context = "\n\n".join(f"{header(p, bundle[p][0])}\n{bundle[p][1]}" for p in paths)
    return context, paths


def answer(question):
    context, paths = retrieve(question)
    if not paths:
        return "No curated policy covers this question.", paths
    return chat(f"{context}\n\nQuestion: {question}", RULES), paths


if __name__ == "__main__":
    question = " ".join(sys.argv[1:]) or "Can I get a refund for avocados that are still rock hard?"
    text, sources = answer(question)
    print(f"{text}\n\n(sources: {', '.join(sources) or 'none'})")
