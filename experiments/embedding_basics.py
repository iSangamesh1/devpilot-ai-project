# The problem

# Suppose DevPilot has 5,000 doc chunks and the user asks: "How do I make my function use more RAM?" The docs say: "Set memorySize to allocate memory for your Lambda." The question has no words in common with that sentence (RAM vs memory, function vs Lambda), so keyword search (Ctrl+F style) fails. We need search by meaning.

# What an embedding is

# An embedding model turns text into a list of numbers (a vector), for example 768 numbers. The model is trained so that texts with similar meaning get vectors that are close together, and unrelated texts end up far apart.

# Think of a map where every sentence is a point. "Increase Lambda memory" and "give my function more RAM" land in the same neighborhood, and "how to bake bread" lands on another continent. A real embedding space just has hundreds of dimensions instead of two.

# Three facts to remember:

# Every text gets a vector of the same length (the "dimension"), no matter how long the text is.
# The numbers aren't human-readable. Only the distances between vectors mean something.
# Embedding models are different from chat models. They don't generate text; they only produce vectors. They're small, cheap and fast.

# Measuring "closeness": cosine similarity

# To compare two vectors, we use cosine similarity, the cosine of the angle between them:

# Close to 1 means very similar meaning (vectors point the same way).
# Around 0 means unrelated.
# Negative values are rare in practice for text.

# cosine(a, b) = (a · b) / (|a| × |b|)

import os
import numpy as np
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

client = OpenAI(
    base_url=os.getenv("LLM_BASE_URL", "http://localhost:11434/v1"),
    api_key=os.getenv("LLM_API_KEY", "ollama"),
)

EMBED_MODEL = os.getenv("EMBED_MODEL", "nomic-embed-text")

def embed(texts: list[str]) -> np.ndarray: 
    """Turn a list of texts into a 2D array: one vector per text."""
    response = client.embeddings.create(model=EMBED_MODEL, input=texts)
    # print('response-->', response)
    # print()
    # print('response data-->',response.data)
    return np.array([item.embedding for item in response.data])

#embed() sends all texts in one call (batching is faster than one call per text) and gets back one vector per text.

def cosine(a: np.ndarray, b: np.ndarray) -> float:
    return float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b)))


if __name__ == "__main__":
    docs = [
        "Set the memorySize property to allocate memory for your Lambda function.",
        "Use the timeout setting to limit how long a function can run.",
        "Terraform state files track the resources you have created.",
        "A recipe for baking sourdough bread at home.",
    ]

    query = "How do I make my function use more RAM?"

    doc_vectors = embed(docs)
    # print('doc_vectors--->', doc_vectors)
    # print('doc_vectors0--->', doc_vectors[0])
    query_vector = embed([query])[0]
    # print('query_vector --->', query_vector)
    # The query is embedded with the same model as the docs. Vectors from different models can't be compared. This is a classic bug: if you change the embedding model later, you must re-embed everything.

    print("vector length (dimension):", len(query_vector))
    print("first 5 numbers:", query_vector[:5], "\n")

    # similarity = cosine(doc_vectors[0], query_vector)

    # print("Document:", docs)
    # print("Query:", query)

    # print("Cosine similarity:", similarity)

    # scores = [(cosine(query_vector, v), d) for v, d in zip(doc_vectors, docs)]
    # for score, doc in sorted(scores, reverse=True):
    #     print(f"{score:.3f}  {doc}")

    # above we have used list comprehension method, so simplyfy that below we have used normal foor loop

    scores = []

    for i in range(len(docs)):
        score = cosine(query_vector, doc_vectors[i])

        scores.append((score, docs[i]))
    print('scores1--->', scores)
    scores.sort(reverse=True)
    print('scores2--->', scores)
    print()

    for item in scores:
        score = item[0]
        # print('item[0]-->', item[0])
        doc = item[1]
        # print('item[1]-->', item[1])
        print(f"{score:.3f}  {doc}")

# Dimension 768: matches the model.
# Same numbers on every run: embeddings are deterministic, so you embed each document once and store the vectors.
# memorySize ranked first (0.635): the model matched "RAM" to "memory" with no shared words, which is semantic search working.
# The gap is small. timeout scored 0.607, only 0.028 behind the right answer.
# Unrelated texts scored about 0.42, not 0: Terraform state files and sourdough bread are almost tied (0.424 vs 0.423). For this model, 0.42 is the "unrelated" floor, so raw scores mean little. What matters is the ranking and the gap.
