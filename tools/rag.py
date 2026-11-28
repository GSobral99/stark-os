import chromadb
import ollama

EMBED_MODEL = "nomic-embed-text"
_client = chromadb.PersistentClient(path="chroma_db")


def get_collection():
    return _client.get_or_create_collection(
        "documents", metadata={"hnsw:space": "cosine"}
    )


def embed(texts: list[str], kind: str) -> list:
    prefix = "search_document: " if kind == "doc" else "search_query: "
    r = ollama.embed(model=EMBED_MODEL, input=[prefix + t for t in texts])
    return r.embeddings


def search(query: str, k: int = 3) -> list[dict]:
    col = get_collection()
    if col.count() == 0:
        return []
    res = col.query(query_embeddings=embed([query], "query"), n_results=k)
    return [
        {"text": d, "source": m["source"], "page": m["page"], "distance": dist}
        for d, m, dist in zip(
            res["documents"][0], res["metadatas"][0], res["distances"][0]
        )
    ]