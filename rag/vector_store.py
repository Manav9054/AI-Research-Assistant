import hashlib
from pathlib import Path
import chromadb

PROJECT_ROOT = Path(__file__).resolve().parent.parent
CHROMA_PATH = str(PROJECT_ROOT / "chroma_db")

# Create a persistent ChromaDB client anchored to the project directory
client = chromadb.PersistentClient(path=CHROMA_PATH)

# Create or access our research collection
collection = client.get_or_create_collection(name="research_papers")


def _to_embedding_list(embeddings):
    if hasattr(embeddings, "tolist"):
        return embeddings.tolist()
    return list(embeddings)


def store_embeddings(text_chunks, embeddings):
    if not text_chunks:
        return "No text chunks available to store."

    embedding_list = _to_embedding_list(embeddings)

    if len(text_chunks) != len(embedding_list):
        return "Error: Number of chunks and embeddings do not match."

    documents = []
    metadatas = []
    ids = []
    valid_embeddings = []

    for chunk, emb in zip(text_chunks, embedding_list):
        text = str(chunk.get("text", "")).strip()
        if not text:
            continue

        source = str(chunk.get("source", "Unknown source"))
        page_number = chunk.get("page_number", "Unknown page")

        chunk_id = hashlib.sha256(
            f"{source}:{page_number}:{text}".encode("utf-8")
        ).hexdigest()

        documents.append(text)
        metadatas.append({
            "source": source,
            "page_number": page_number
        })
        ids.append(chunk_id)
        valid_embeddings.append(emb)

    if not documents:
        return "No non-empty text chunks available to store."

    # Remove older chunks of the same papers, so a re-uploaded file never mixes
    # with an earlier version of itself.
    current_sources = sorted({item["source"] for item in metadatas})
    collection.delete(where={"source": {"$in": current_sources}})

    collection.upsert(
        ids=ids,
        documents=documents,
        embeddings=valid_embeddings,
        metadatas=metadatas
    )

    return f"Successfully stored or updated {len(documents)} text chunks in ChromaDB."
