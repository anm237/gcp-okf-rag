"""Hybrid: route each question to OKF, RAG or both. When both are used, OKF wins.

    python hybrid.py                   # the 3 sample questions
    python hybrid.py "your question"
"""
import sys

import okf
import rag

ROUTER = """Which source does a grocery store assistant need for this question?
OKF = curated policy: refunds for spoiled fruits and vegetables, loyalty perks, unripe fruit.
RAG = customer reviews: opinions about fruits and vegetables.
Reply with one word: OKF, RAG or BOTH.

Question: {question}"""

RULES = (
    "You are FreshCart's store assistant. POLICY files are the source of truth for rules. "
    "REVIEWS are customer opinions. If a review contradicts a policy, follow the policy and "
    "point out the conflict. Cite policy paths and review ids."
)

QUESTIONS = [
    "Can I get a refund for avocados that are still rock hard?",  # OKF; review rev-007 says otherwise
    "Which vegetables do customers say their kids actually eat?",  # RAG; no policy covers it
    "I'm a FreshRewards Gold member and my strawberries were moldy. "
    "What do I get back, and which other berries are people happy with?",  # BOTH
]


def answer(question):
    reply = okf.chat(ROUTER.format(question=question)).upper()
    route = next((r for r in ("BOTH", "OKF", "RAG") if r in reply), "BOTH")  # unsure? use both
    if route == "OKF":
        return route, *okf.answer(question)
    if route == "RAG":
        return route, *rag.answer(question)
    policy, paths = okf.retrieve(question)
    reviews, ids = rag.retrieve(question)
    prompt = f"POLICY files:\n{policy or '(none)'}\n\nREVIEWS:\n{reviews}\n\nQuestion: {question}"
    return route, okf.chat(prompt, RULES), paths + ids


if __name__ == "__main__":
    for q in [" ".join(sys.argv[1:])] if sys.argv[1:] else QUESTIONS:
        route, text, sources = answer(q)
        print(f"\nQ: {q}\n[{route}] {text}\n(sources: {', '.join(sources) or 'none'})")
