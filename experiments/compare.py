import json
from search import search
from rerank import search_reranked
from hybrid import search_hybrid

cases = json.load(open("eval_set.json"))
answerable = [c for c in cases if c["should_answer"]]


def report(name, search_fn):
    first = top3 = 0
    for c in answerable:
        headings = [h["heading"] for h in search_fn(c["question"], k=3)]
        first += headings[0] == c["gold_heading"]
        top3 += c["gold_heading"] in headings
        if headings[0] != c["gold_heading"]:
            print(f"  [{name}] NOT FIRST: {c['question']} -> {headings}")
    print(f"{name}: first {first}/{len(answerable)}, top 3 {top3}/{len(answerable)}\n")


report("vector  ", search)
report("reranked", search_reranked)
report("hybrid  ", search_hybrid)
