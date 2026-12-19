# search.py	Module 4	Embeds a question and returns the top chunks with scores.
from ingest import get_collection
from embedding_basics import embed


def search(query: str, k: int = 3, source: str | None = None) -> list[dict]:
    collection = get_collection()  # Open the database saved by ingest.py
    # this converts np array to list
    # Embed the question with the same model used for the documents, adding the search_query: prefix that nomic-embed-text expects.
    query_vector = embed(["search_query: " + query])[0].tolist()

    kwargs = {"query_embeddings": [query_vector], "n_results": k}
    if source:
        # Optional filter: if you pass source="terraform-lambda.md", only chunks from that file are searched. # metadata filter
        kwargs["where"] = {"source": source}

    res = collection.query(**kwargs)  # Ask Chroma to find the nearest vectors.

    # Repackage the results. Chroma returns parallel lists (texts, metadata, distances) wrapped in an extra list, because it can handle several queries at once, which is why we take [0]. zip walks the three lists together. score = 1 - distance converts Chroma's distance back into a similarity (higher = closer).
    hits = []
    for doc, meta, dist in zip(res["documents"][0], res["metadatas"][0], res["distances"][0]):
        hits.append({
            "text": doc,
            "source": meta["source"],
            "heading": meta["heading"],
            "score": 1 - dist,      # cosine distance -> similarity
        })
    # Return a clean list of dictionaries: text, source, heading, score.
    return hits


if __name__ == "__main__":
    for q in ["How do I give my function more RAM?",
              "What is the maximum timeout?",
              "How do I bake sourdough bread?"]:
        print(f"\nQ: {q}")
        for h in search(q):
            print(f"  {h['score']:.3f} [{h['source']} > {h['heading']}]")
            print("     ", h["text"][:90].replace("\n", " "), "...")
