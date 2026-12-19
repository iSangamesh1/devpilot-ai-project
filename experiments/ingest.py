# ingest.py	Module 4	Pipeline: read docs, chunk, embed, store in Chroma.
from pathlib import Path
import chromadb

from chunking_basics import markdown_chunks
from embedding_basics import embed

DOCS_DIR = Path("docs")
DB_PATH = "chroma_db"
COLLECTION = "devpilot_docs"
BATCH = 32


def get_collection():
    client = chromadb.PersistentClient(path=DB_PATH)
    return client.get_or_create_collection(
        name=COLLECTION,
        metadata={"hnsw:space": "cosine"},
    )


def ingest():
    collection = get_collection()

    # 1. Load + chunk every markdown file
    chunks = []
    files = sorted(DOCS_DIR.glob("**/*.md"))
    print(f"markdown files found: {len(files)}")
    for path in files:
        text = path.read_text(encoding="utf-8")
        file_chunks = markdown_chunks(text, source=path.name)
        print(f"  {path.name}: {len(text)} chars -> {len(file_chunks)} chunks")
        chunks.extend(file_chunks)

    if not chunks:
        print("No chunks found. Check the docs/ folder.")
        return

    sizes = [len(c.text) for c in chunks]
    print(
        f"chunk size chars: min={min(sizes)} avg={sum(sizes)//len(sizes)} max={max(sizes)}")

    # 2. Embed in batches and store   <-- this part must be inside ingest()
    for i in range(0, len(chunks), BATCH):
        batch = chunks[i:i + BATCH]
        vectors = embed(["search_document: " + c.text for c in batch])
        collection.upsert(
            ids=[f"{c.source}-{c.chunk_id}" for c in batch],
            documents=[c.text for c in batch],
            embeddings=vectors.tolist(),
            metadatas=[{"source": c.source, "heading": c.heading}
                       for c in batch],
        )
        print(f"  stored {i + len(batch)}/{len(chunks)}")

    print("total in collection:", collection.count())
    # print('Chunks--->',  chunks) # to see what are chunks


if __name__ == "__main__":
    ingest()
