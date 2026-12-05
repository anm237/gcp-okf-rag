# gcp-okf-rag

A small demo comparing **OKF** (Open Knowledge Format) and **RAG** for a fictional grocery store, using Gemini 3.8 Flash on Vertex AI.

- `okf.py` answers from curated policies in `okf_bundle/`
- `rag.py` answers from customer reviews in `rag_corpus/`
- `hybrid.py` routes each question to OKF, RAG or both (policies win on conflict)

## Setup

```bash
gcloud auth application-default login
export GOOGLE_CLOUD_PROJECT=your-gcp-project-id

python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Run

```bash
python okf.py "Can I get a refund for avocados that are still rock hard?"
python rag.py "Can I get a refund for avocados that are still rock hard?"
python hybrid.py                 # runs 3 sample questions
```
