# AI Research Assistant

A local Retrieval-Augmented Generation (RAG) and 6-agent LangGraph system for evidence-grounded academic research synthesis with a Gradio web interface. Built to run locally with `PyMuPDF`, `SentenceTransformers` (`all-MiniLM-L6-v2`), `ChromaDB`, `LangGraph`, and `Ollama` (`gemma3:1b`) without requiring paid cloud LLM APIs.

## Overview

AI Research Assistant allows users to submit a research question and upload one or more PDF papers through a Gradio interface (`http://127.0.0.1:7860`). The application extracts text from uploaded PDFs, chunks and embeds passages into a local ChromaDB vector store, fetches bibliographic metadata from OpenAlex, coordinates a six-agent LangGraph workflow, checks extracted claims against verbatim quotes from retrieved passages, and outputs a structured 10-section Markdown report (also saved locally under `reports/`).

## Architecture & Workflow

- **RAG Pipeline (`rag/`):**
  - `document_loader.py`: Extracts per-page text from uploaded PDFs via `PyMuPDF`.
  - `text_splitter.py`: Splits extracted text across sentence boundaries with overlap and chunk-size guards.
  - `embeddings.py`: Computes local dense embeddings using `SentenceTransformers` (`all-MiniLM-L6-v2`, 384 dimensions).
  - `vector_store.py` & `retriever.py`: Persists vectors in `ChromaDB` (`chroma_db/`) and retrieves relevant passages with cosine similarity deduplication.
- **6-Agent LangGraph Workflow (`research/` & `agents/`):**
  1. **Coordinator Agent:** Establishes the research question, objectives, and evidence constraints.
  2. **Search Agent:** Queries the OpenAlex API for related publication metadata.
  3. **Analysis Agent:** Extracts candidate findings and supporting quotes from retrieved PDF passages.
  4. **Comparison Agent:** Contrasts uploaded PDFs with OpenAlex metadata while keeping metadata separate from full-text findings.
  5. **Verification Agent:** Validates required finding fields and checks whether cited quotes appear verbatim in the corresponding retrieved passages.
  6. **Report Writing Agent:** Compiles the 10-section Markdown report and writes a timestamped copy to `reports/`.
- **UI & Utilities (`app.py`, `utils/`):**
  - `app.py`: Launches the Gradio UI and orchestrates end-to-end execution.
  - `utils/llm_config.py`: Configures local Ollama model access (`gemma3:1b` by default) via environment variables.
  - `utils/validators.py`: Validates user questions, uploaded files, and workflow inputs.

## Setup & Usage

1. Install [Ollama](https://ollama.com/) and pull the local model:
   ```bash
   ollama pull gemma3:1b

   ## Evaluation & Testing

Tested across three distinct research domains (medical imaging, robotics navigation/control, and reinforcement learning/planning), including multi-PDF retrieval, using local `all-MiniLM-L6-v2` embeddings, `ChromaDB`, and `gemma3:1b` via Ollama:

| Test # | Topic & PDF(s) | Question | Relevant Retrieval | Findings Extracted | Quote-Verified | Rejected | Key Observation |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | Medical Imaging (`brainsci-13-01320.pdf`) | What evaluation metrics and accuracy scores were reported for the proposed and baseline models? | Yes (pp. 12, 13, 15) | 1 | 0 | 1 | Retrieved exact metrics & `97.84%` vs. baselines; verifier rejected malformed `EVIDENCE_ID` (`Brain Sci. 2023...` instead of `E1`) |
| 2 | Robotics / Control (`2511.05798v1.pdf`) | What navigation or control methods and experimental results are reported in this study? | Yes (pp. 4–6) | 14 | 0 | 0 | Retrieved closed-loop re-planning, 37 cm drop, granular terrain & 8° ramp tests; model omitted structured tags so 0 passed quote check |
| 3 | AI / RL & Planning (`1906.07371v1.pdf`, `2006.15009v4.pdf`) | What planning or learning methods and experimental findings are reported across these papers? | Yes (multi-PDF: pp. 3, 5 & pp. 2, 28) | 7 | 0 | 0 | Retrieved hierarchical/lazy planning & unified RL-planning excerpts across multiple PDFs; model omitted structured tags so 0 passed quote check |