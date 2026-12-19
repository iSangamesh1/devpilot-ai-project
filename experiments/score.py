# score.py	Module 6	Shows the top similarity score for each question, to judge the threshold.

# Python's built-in json module allows you to read and work with JSON files.
import json
from search import search

# This reads your eval_set.json file and converts its JSON contents into Python objects.
for c in json.load(open("eval_set.json")):
    # Retrieve the top similarity score
    top = search(c["question"], k=1)[0]["score"]
    print(f"{top:.3f}  answerable={c['should_answer']}  {c['question']}")

# cases = json.load(open("eval_set.json"))

# converts to this
# [
#     {
#         "question": "What is AWS Lambda?",
#         "should_answer": true
#     },
#     {
#         "question": "What is the capital of France?",
#         "should_answer": false
#     }
# ]

# Becomes a Python list of dictionaries
# cases = [
#     {
#         "question": "What is AWS Lambda?",
#         "should_answer": True
#     },
#     {
#         "question": "What is the capital of France?",
#         "should_answer": False
#     }
# ]

# c["question"]
# Reurns
# What is AWS Lambda?

# Search ChromaDB
# search(c["question"], k=1)
# k=1 means retrieve only the top one matching document chunk.
# [
#     {
#         "text": "AWS Lambda runs your code without managing servers.",
#         "heading": "Lambda functions",
#         "score": 0.89
#     }
# ]

# search(c["question"], k=1)[0]
# Why [0]?
# Because search() returns a list, and Python list indexing starts at zero.
# So [0] retrieves the first (highest-ranked) search result.

# Extract its score
# search(c["question"], k=1)[0]["score"]
# 0.89
