import json
import time
from agent import run

cases = json.load(open("eval_set.json"))
good = 0

for c in cases:
    answer, path = run(c["question"])
    refused = "i don't know" in answer.lower()
    if c["should_answer"]:
        ok = (not refused) and all(k.lower() in answer.lower()
                                   for k in c["answer_keywords"])
    else:
        ok = refused
    good += ok
    if not ok:
        print("FAILED:", c["question"])
        print("   path:  ", " -> ".join(path))
        print("   answer:", answer[:300], "\n")
    time.sleep(8)         

print(f"{good}/{len(cases)} correct")
