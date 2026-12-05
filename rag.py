"""RAG: search raw customer reviews and answer from the best matches.

Retrieval here is simple keyword matching, so the demo needs only one model.
A production system would use embeddings and a vector database instead.

    python rag.py "Which vegetables do customers say their kids actually eat?"
"""
import json
import re
import sys
from pathlib import Path

from okf import chat  # same Gemini helper

REVIEWS = Path(__file__).parent / "rag_corpus" / "reviews.jsonl"
STOP = {"the", "and", "for", "are", "does", "that", "which", "what", "can", "get", "with",
        "this", "still", "people", "customers", "say", "actually", "other", "back", "were", "their"}

RULES = (
    "You are FreshCart's store assistant. Answer using the reviews given and cite their ids "
    "like [rev-003]. If the reviews don't answer it, say so."
)


def keywords(text):
    """Lowercase words of 3+ letters, minus common words, with a trailing 's' removed."""
    return {w.rstrip("s") for w in re.findall(r"[a-z]{3,}", text.lower()) if w not in STOP}


def retrieve(question, k=5):
    """Score each review by how many question keywords it contains, return the top k."""
    lines = REVIEWS.read_text(encoding="utf-8").splitlines()
    reviews = [json.loads(line) for line in lines if line.strip()]
    words = keywords(question)
    top = sorted(reviews, key=lambda r: sum(w in r["text"].lower() for w in words), reverse=True)[:k]
    return "\n".join(f"[{r['id']}] {r['text']}" for r in top), [r["id"] for r in top]


def answer(question):
    context, ids = retrieve(question)
    return chat(f"Reviews:\n{context}\n\nQuestion: {question}", RULES), ids


if __name__ == "__main__":
    question = " ".join(sys.argv[1:]) or "Which vegetables do customers say their kids actually eat?"
    text, sources = answer(question)
    print(f"{text}\n\n(sources: {', '.join(sources)})")
