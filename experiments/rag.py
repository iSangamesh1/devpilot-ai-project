# rag.py	Module 5	The full RAG pipeline: search, score gate, prompt, LLM, answer with sources.
# Module 5: Naive RAG (The first working pipeline)

# RAG stands for Retrieval-Augmented Generation:

# question → embed → search vector DB → top-k chunks
#                                           │
#         ┌─────────────────────────────────┘
#         ▼
# prompt = instructions + chunks + question → LLM → answer with citations

# The new part is augmentation: putting the retrieved chunks into the prompt, and telling the model how to use them.

# What goes into the prompt
# System prompt (rules): answer only from the context, say "I don't know" if the answer isn't there, and cite sources.
# Context: each chunk numbered [1], [2], [3] with its source and heading, so the model can cite them and you can verify.
# Question: the user's question, placed last.
# Temperature 0: you want grounded and repeatable, not creative.

# Two layers against hallucination
# Retrieval gate (code): if even the best chunk scores below MIN_SCORE, don't call the LLM at all. This is cheap and reliable.
# Prompt instruction: tell the model to refuse when the context lacks the answer. This is helpful but not guaranteed, especially for small local models like llama3.2. You'll test that below.

import os
from dotenv import load_dotenv
from openai import OpenAI

from search import search

load_dotenv()

client = OpenAI(
    base_url=os.getenv("LLM_BASE_URL", "http://localhost:11434/v1"),
    api_key=os.getenv("LLM_API_KEY", "ollama"),
)
MODEL = os.getenv("LLM_MODEL", "llama3.2")

TOP_K = 3
MIN_SCORE = 0.55
NO_ANSWER = "I don't know based on the provided docs."

SYSTEM_PROMPT = f"""You are DevPilot, an assistant for developers.

Rules:
- Use ONLY the numbered context below. Do not use outside knowledge, even if you know the answer.
- If the context does not clearly answer the question, reply exactly: "{NO_ANSWER}"
- After each fact, cite the context number like [1].
- Be concise."""


def build_context(hits: list[dict]) -> str:
    blocks = []
    for i, h in enumerate(hits, start=1):
        blocks.append(
            f"[{i}] (source: {h['source']} > {h['heading']})\n{h['text']}")
    return "\n\n".join(blocks)


def answer(question: str, k: int = TOP_K, min_score: float = MIN_SCORE) -> dict:
    hits = search(question, k=k)
    relevant = [h for h in hits if h["score"] >= min_score]

    # Layer 1: retrieval gate. Nothing relevant -> don't even call the LLM.
    if not relevant:
        return {"answer": NO_ANSWER, "sources": [], "hits": hits, "llm_called": False}

    user_message = (
        f"Context:\n{build_context(relevant)}\n\nQuestion: {question}\n\n"
        f'Use only the context above. If the answer is not there, say "{NO_ANSWER}"'
    )
    response = client.chat.completions.create(
        model=MODEL,
        max_tokens=400,
        temperature=0,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_message},
        ],
    )
    return {
        "answer": response.choices[0].message.content,
        "finish_reason": response.choices[0].finish_reason,
        "sources": [f"{h['source']} > {h['heading']}" for h in relevant],
        "hits": hits,
        "llm_called": True,
        "tokens_in": response.usage.prompt_tokens,
        "tokens_out": response.usage.completion_tokens,
    }


if __name__ == "__main__":
    questions = [
        "How do I give my function more RAM?",
        "What is the maximum timeout?",
        "How do I bake sourdough bread?",
    ]
    for q in questions:
        result = answer(q)
        print(f"\nQ: {q}")
        print("A:", result["answer"])
        print("sources:", result["sources"])
        print("llm_called:", result["llm_called"],
              "| tokens:", result.get("tokens_in"), "/", result.get("tokens_out"))


# Response ->
# (devpilot-ai) sangamesh.narayanpethkar@E1403608 devpilot-ai % python rag.py

# Q: How do I give my function more RAM?
# A: To give your function more RAM, you can increase the `memorySize` property in your Lambda function configuration. For example, in the configuration example provided, the `hello` function is configured with 512 MB of memory. To increase this to more RAM, you would update the `memorySize` property to a higher value, such as 1024 or 2048 MB. [2]
# sources: ['lambda-functions.md > Memory Size', 'lambda-functions.md > Configuration Example', 'lambda-functions.md > Execution Role']
# llm_called: True | tokens: 299 / 81

# Q: What is the maximum timeout?
# A: The maximum timeout is 900 seconds (15 minutes). [1]
# sources: ['lambda-functions.md > Timeout', 'lambda-functions.md > Configuration Example', 'lambda-functions.md > Memory Size']
# llm_called: True | tokens: 283 / 15

# Q: How do I bake sourdough bread?
# A: I don't know based on the provided docs.
# sources: []
# llm_called: False | tokens: None / None

# Problems in the RAM answer:

# The citation is only half right. The instruction to raise memorySize comes from chunk [1] (Memory Size), but the answer cites only [2] (the YAML example, where the 512 MB value lives). Small models often attach citations loosely, so don't treat them as proof.
# "such as 1024 or 2048 MB" may be the model's own suggestion. Check lambda-functions.md: if those values aren't there, the model added them from its general knowledge. They're harmless here, but it's the same mechanism as a harmful hallucination.

# The threshold is loose. MIN_SCORE = 0.55 blocked bread, but it let through weak chunks: "Execution Role" (about 0.55) was passed to the LLM for the RAM question, and "Configuration Example" and "Memory Size" went along with the timeout question. They weren't harmful, but they add noise and tokens. A fixed number is crude, and the right value depends on your data. We shouldn't guess it, we should measure it.
