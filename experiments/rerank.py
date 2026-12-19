from sentence_transformers import CrossEncoder
from search import search

model = CrossEncoder("cross-encoder/ms-marco-MiniLM-L-6-v2")


def search_reranked(query, k=3, fetch=10):
    # stage 1: vector search, wide net
    hits = search(query, k=fetch)
    pairs = [(query, h["text"])
             for h in hits]          # (question, chunk) pairs
    # stage 2: reranker scores each pair
    scores = model.predict(pairs)
    for hit, score in zip(hits, scores):
        # keep the old score for comparison
        hit["vector_score"] = hit["score"]
        # replace with reranker score
        hit["score"] = float(score)
    hits.sort(key=lambda h: h["score"], reverse=True)
    return hits[:k]
