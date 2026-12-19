import re
from rank_bm25 import BM25Okapi
from ingest import get_collection
from search import search


def tokenize(text):
    # keeps names like memory_size whole
    return re.findall(r"[a-z0-9_]+", text.lower())


# Build the keyword index once, from every chunk stored in Chroma
data = get_collection().get()
texts = data["documents"]
metas = data["metadatas"]
bm25 = BM25Okapi([tokenize(t) for t in texts])


def keyword_search(query, k=10):
    scores = bm25.get_scores(tokenize(query))
    best = sorted(range(len(texts)), key=lambda i: scores[i], reverse=True)[:k]
    return [
        {"text": texts[i], "source": metas[i]
            ["source"], "heading": metas[i]["heading"]}
        # skip chunks with no matching word
        for i in best if scores[i] > 0
    ]


def search_hybrid(query, k=3, fetch=10):
    vector_hits = search(query, k=fetch)
    keyword_hits = keyword_search(query, k=fetch)

    # chunk text -> [score, hit]
    fused = {}
    for hits in (vector_hits, keyword_hits):
        for rank, hit in enumerate(hits, start=1):
            entry = fused.setdefault(hit["text"], [0.0, hit])
            entry[0] += 1 / (60 + rank)

    ranked = sorted(fused.values(), key=lambda e: e[0], reverse=True)
    return [{**hit, "score": score} for score, hit in ranked[:k]]
