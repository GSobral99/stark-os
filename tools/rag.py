import re

import chromadb
import ollama

EMBED_MODEL = "bge-m3"

DOCS_RE = re.compile(
    r"\b(documents?|pdfs?|slides?|(?<!of )courses?|lectures?|syllabus|chapters?|"
    r"deadlines?|due dates?|reports?|presentations?|exams?|"
    r"documentos?|apontamentos|cursos?|cadeiras?|disciplinas?|aulas?|cap[íi]tulos?|"
    r"prazos?|entregas?|relat[óo]rios?|apresenta(?:ção|ções|cao|coes)|exames?)\b",
    re.IGNORECASE,
)


def wants_docs(text: str) -> bool:
    """True when the question seems to be about the user's documents. Each lookup makes
    Ollama swap the answer model for the embedding model and back, which is very slow
    with little RAM. A wrong True only costs time: the distance threshold still applies."""
    return bool(DOCS_RE.search(text))


def embed(texts: list[str], kind: str) -> list:
    r = ollama.embed(model=EMBED_MODEL, input=texts)
    return r.embeddings

_client = chromadb.PersistentClient(path="chroma_db")


def get_collection():
    return _client.get_or_create_collection(
        "documents", metadata={"hnsw:space": "cosine"}
    )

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