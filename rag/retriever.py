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


def retrieve_relevant_chunks(question, top_k=5, candidate_multiplier=3):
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

    results = collection.query(
        query_embeddings=[query_vec],
        n_results=n_results,
        include=["documents", "distances", "metadatas", "embeddings"]
    )

    documents_list = (results.get("documents") or [[]])[0]
    distances_list = (results.get("distances") or [[]])[0]
    metadatas_list = (results.get("metadatas") or [[]])[0]
    embeddings_list = (results.get("embeddings") or [[]])[0]

    if not documents_list:
        return []

    # Only filter obvious reference list headers, avoiding overly broad keywords
    # like "doi.org" or "proceedings of the" that can appear in valid body text.
    reference_markers = (
        "\nreferences\n",
        "\nbibliography\n",
        "references\n\n",
        "bibliography\n\n"
    )

    # Reuse stored ChromaDB embeddings when available; fallback to encoding only if needed.
    has_stored_embeddings = (
        len(embeddings_list) == len(documents_list)
        and all(emb is not None and len(emb) > 0 for emb in embeddings_list)
    )
    fallback_embeddings = (
        [] if has_stored_embeddings else generate_embeddings(documents_list)
    )

    retrieved_chunks = []
    seen_documents = set()
    seen_embeddings = []

    for i, document in enumerate(documents_list):
        if not document or not document.strip():
            continue

        normalized_doc_key = " ".join(document.lower().split())
        if normalized_doc_key in seen_documents:
            continue

        doc_lower = document.lower()
        if doc_lower.strip() in {"references", "bibliography"} or any(
            marker in doc_lower for marker in reference_markers
        ):
            continue

        doc_embedding = (
            embeddings_list[i]
            if has_stored_embeddings
            else fallback_embeddings[i]
        )

        is_duplicate = any(
            _cosine_similarity(doc_embedding, existing_emb) > SIMILARITY_THRESHOLD
            for existing_emb in seen_embeddings
        )

        if is_duplicate:
            continue

        seen_documents.add(normalized_doc_key)
        seen_embeddings.append(doc_embedding)

        metadata = metadatas_list[i] if i < len(metadatas_list) and metadatas_list[i] else {}
        distance = distances_list[i] if i < len(distances_list) else 0.0

        retrieved_chunks.append({
            "text": document,
            "distance": distance,
            "source": metadata.get("source", "Unknown source"),
            "page_number": metadata.get("page_number", "Unknown page")
        })

    retrieved_chunks.sort(key=lambda x: x["distance"])

    return retrieved_chunks[:top_k]