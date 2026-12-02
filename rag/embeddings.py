from sentence_transformers import SentenceTransformer

MODEL_NAME = "all-MiniLM-L6-v2"

_model = None


def load_embedding_model():
    global _model

    if _model is None:
        _model = SentenceTransformer(MODEL_NAME)

    return _model


def generate_embeddings(text_chunks, show_progress_bar=False):
    if not text_chunks:
        return []

    if isinstance(text_chunks, str):
        text_chunks = [text_chunks]

    cleaned_chunks = [
        chunk if isinstance(chunk, str) else str(chunk)
        for chunk in text_chunks
    ]

    if not any(chunk.strip() for chunk in cleaned_chunks):
        return []

    model = load_embedding_model()

    embeddings = model.encode(
        cleaned_chunks,
        convert_to_numpy=True,
        show_progress_bar=show_progress_bar
    )

    return embeddings