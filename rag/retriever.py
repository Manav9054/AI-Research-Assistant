import numpy as np
from rag.embeddings import generate_embeddings
from rag.vector_store import collection

SIMILARITY_THRESHOLD = 0.90


def _cosine_similarity(vec_a, vec_b):
    a = np.asarray(vec_a, dtype=np.float64)
    b = np.asarray(vec_b, dtype=np.float64)

    norm_a = np.linalg.norm(a)
    norm_b = np.linalg.norm(b)

    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0

    return float(np.dot(a, b) / (norm_a * norm_b))


# Only filter obvious reference list headers, avoiding overly broad keywords
# like "doi.org" or "proceedings of the" that can appear in valid body text.
REFERENCE_MARKERS = (
    "\nreferences\n",
    "\nbibliography\n",
    "references\n\n",
    "bibliography\n\n"
)


def _is_reference_list(document):
    doc_lower = document.lower()
    return doc_lower.strip() in {"references", "bibliography"} or any(
        marker in doc_lower for marker in REFERENCE_MARKERS
    )


def _query_candidates(query_vec, n_results, source=None):
    """Return ranked, de-duplicated passages, optionally from one paper only."""
    query_args = {
        "query_embeddings": [query_vec],
        "n_results": n_results,
        "include": ["documents", "distances", "metadatas", "embeddings"]
    }
    if source is not None:
        query_args["where"] = {"source": source}

    results = collection.query(**query_args)

    documents = (results.get("documents") or [[]])[0]
    distances = (results.get("distances") or [[]])[0]
    metadatas = (results.get("metadatas") or [[]])[0]
    stored = results.get("embeddings")
    embeddings = stored[0] if stored is not None and len(stored) > 0 else []

    if not documents:
        return []

    # Reuse stored ChromaDB embeddings when available; encode only if needed.
    if len(embeddings) != len(documents) or any(emb is None for emb in embeddings):
        embeddings = generate_embeddings(documents)

    candidates = []
    seen_documents = set()

    for document, distance, metadata, embedding in zip(
        documents, distances, metadatas, embeddings
    ):
        if not document or not document.strip() or _is_reference_list(document):
            continue

        key = " ".join(document.lower().split())
        if key in seen_documents:
            continue

        if any(
            _cosine_similarity(embedding, item["embedding"]) > SIMILARITY_THRESHOLD
            for item in candidates
        ):
            continue

        seen_documents.add(key)
        metadata = metadata or {}
        candidates.append({
            "text": document,
            "distance": distance,
            "source": metadata.get("source", "Unknown source"),
            "page_number": metadata.get("page_number", "Unknown page"),
            "embedding": embedding
        })

    candidates.sort(key=lambda item: item["distance"])
    return candidates


def retrieve_relevant_chunks(
    question, top_k=5, candidate_multiplier=3, sources=None
):
    """Retrieve the passages most relevant to the question.

    When `sources` is given, only those papers are searched, and every one of
    them contributes its best passage before the remaining places are filled
    by overall relevance.
    """
    if not question or not isinstance(question, str) or not question.strip():
        return []

    if top_k < 1 or candidate_multiplier < 1:
        return []

    total_chunks = collection.count()
    if total_chunks == 0:
        return []

    question_embedding = generate_embeddings([question.strip()])
    if len(question_embedding) == 0:
        return []

    query_vec = (
        question_embedding[0].tolist()
        if hasattr(question_embedding[0], "tolist")
        else list(question_embedding[0])
    )

    n_results = min(top_k * candidate_multiplier, total_chunks)
    paper_names = list(dict.fromkeys(sources or []))

    if paper_names:
        per_paper = [
            _query_candidates(query_vec, n_results, source=name)
            for name in paper_names
        ]
        selected = [items[0] for items in per_paper if items]
        remaining = sorted(
            (item for items in per_paper for item in items[1:]),
            key=lambda item: item["distance"]
        )
        limit = max(top_k, len(selected))
        selected.extend(remaining[:limit - len(selected)])
    else:
        selected = _query_candidates(query_vec, n_results)[:top_k]

    selected.sort(key=lambda item: item["distance"])

    return [
        {key: value for key, value in item.items() if key != "embedding"}
        for item in selected
    ]
