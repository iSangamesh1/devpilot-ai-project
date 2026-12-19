# eval_simple.py	Module 6	Runs the test set and reports retrieval and answer scores.
import json
from search import search
from rag import answer


def load_cases():
    with open("eval_set.json") as f:
        # json.load() reads JSON from the file and converts it into Python objects.
        return json.load(f)


def check_retrieval(cases):
    answerable = [c for c in cases if c["should_answer"]]
    first = top3 = 0
    for c in answerable:
        headings = [h["heading"] for h in search(c["question"], k=3)]
        if headings[0] == c["gold_heading"]:
            first += 1
        else:
            print("  NOT FIRST:", c["question"], "->", headings)
        if c["gold_heading"] in headings:
            top3 += 1
        else:
            print("  MISSED:", c["question"], "->", headings)
    print(
        f"Retrieval: right chunk first {first}/{len(answerable)}, in top 3 {top3}/{len(answerable)}")


def check_answers(cases):
    good = 0
    for c in cases:
        reply = answer(c["question"])["answer"]
        refused = "i don't know" in reply.lower()
        if c["should_answer"]:
            ok = (not refused) and all(k.lower() in reply.lower()
                                       for k in c["answer_keywords"])
        else:
            ok = refused
        good += ok
        if not ok:
            print("  FAILED:", c["question"], "->", reply[:100])
    print(f"Answers: {good}/{len(cases)} correct")


if __name__ == "__main__":
    cases = load_cases()  # It returns a list containing 14 dictionaries.
    check_retrieval(cases)
    check_answers(cases)

#     print(type(cases))
#     print(len(cases))
#     print(cases[0])

#     "gold_heading": "Timeout", -> The term gold is commonly used in machine learning evaluation to mean the reference or ground-truth answer. Your gold heading is your manually defined expected answer. It isn't automatically discovered by ChromaDB.
