from pathlib import Path
from pypdf import PdfReader
from tools.rag import get_collection, embed

DOCS = Path("docs")
CHUNK_WORDS = 300
OVERLAP = 50
BATCH = 16


def chunk(text: str):
    words = text.split()
    step = CHUNK_WORDS - OVERLAP
    for i in range(0, len(words), step):
        piece = " ".join(words[i : i + CHUNK_WORDS])
        if piece:
            yield piece
        if i + CHUNK_WORDS >= len(words):
            break


def ingest():
    col = get_collection()
    pdfs = sorted(DOCS.glob("*.pdf"))
    if not pdfs:
        print("No PDFs found in docs/")
        return
    for pdf in pdfs:
        ids, texts, metas = [], [], []
        for page_no, page in enumerate(PdfReader(pdf).pages, start=1):
            for j, piece in enumerate(chunk(page.extract_text() or "")):
                ids.append(f"{pdf.name}-p{page_no}-{j}")
                texts.append(piece)
                metas.append({"source": pdf.name, "page": page_no})
        for i in range(0, len(texts), BATCH):
            col.upsert(
                ids=ids[i : i + BATCH],
                documents=texts[i : i + BATCH],
                embeddings=embed(texts[i : i + BATCH], "doc"),
                metadatas=metas[i : i + BATCH],
            )
        print(f"{pdf.name}: {len(texts)} chunks")
    print(f"Total in database: {col.count()}")


if __name__ == "__main__":
    ingest()