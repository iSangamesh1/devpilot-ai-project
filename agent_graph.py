import os
from typing import TypedDict
from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langchain_core.tools import tool
from langgraph.graph import StateGraph, START, END
import re  # this is for chatgpt response in generate

from retrieval import retriever, prompt, format_docs

load_dotenv()
llm = ChatGroq(model=os.getenv(
    "GROQ_MODEL", "openai/gpt-oss-120b"), temperature=0)
if os.getenv("USE_OLLAMA") == "1":                       # optional local fallback
    from langchain_ollama import ChatOllama
    llm = ChatOllama(model="llama3.2", temperature=0)

NO_ANSWER = "I don't know based on the provided docs."


# ---------- the tool ----------
@tool
def draft_config(request: str) -> str:
    """Write a serverless.yml or Terraform config snippet. Use this ONLY when the user
    asks to create, generate or write a config. Do not use it for questions."""
    docs = retriever.invoke(request)
    reply = llm.invoke(
        f"Documentation:\n{format_docs(docs)}\n\n"
        f"Write a minimal config for this request: {request}\n"
        "Use only syntax shown in the documentation. Return only the code block."
    )
    return reply.content


llm_with_tool = llm.bind_tools([draft_config])


# ---------- state ----------
class State(TypedDict):
    question: str
    tool_call: dict
    docs: list
    relevant: bool
    answer: str
    supported: bool


# ---------- nodes ----------
def decide(state: State):
    msg = llm_with_tool.invoke([
        ("system", "You are DevPilot. Call draft_config only if the user asks you to create, "
                   "generate or write a config. For questions, do not call any tool."),
        ("human", state["question"]),
    ])
    return {"tool_call": msg.tool_calls[0] if msg.tool_calls else None}


def draft(state: State):
    return {"answer": draft_config.invoke(state["tool_call"]["args"])}


def retrieve(state: State):
    return {"docs": retriever.invoke(state["question"])}


def grade_docs(state: State):
    reply = llm.invoke(
        f"Context:\n{format_docs(state['docs'])}\n\nQuestion: {state['question']}\n\n"
        "Does the context contain the information needed to answer the question? "
        "Reply only YES or NO."
    ).content
    return {"relevant": reply.strip().upper().startswith("YES")}


def generate(state: State):
    messages = prompt.invoke({"context": format_docs(state["docs"]),
                              "question": state["question"]})
    # call the model first
    text = llm.invoke(messages).content
    # then tidy the output
    text = text.replace("【", "[").replace("】", "]")
    text = re.sub(r"†L\d+(-L\d+)?", "", text).replace("**", "")
    return {"answer": text}


def check_answer(state: State):
    reply = llm.invoke(
        f"Context:\n{format_docs(state['docs'])}\n\nAnswer:\n{state['answer']}\n\n"
        "Is every claim in the answer supported by the context? Reply only YES or NO."
    ).content
    return {"supported": reply.strip().upper().startswith("YES")}


def no_answer(state: State):
    return {"answer": NO_ANSWER}


# ---------- routing ----------
def after_decide(state: State):
    return "draft" if state["tool_call"] else "retrieve"


def after_grade(state: State):
    return "generate" if state["relevant"] else "no_answer"


def after_generate(state: State):
    return "done" if "i don't know" in state["answer"].lower() else "check_answer"


def after_check(state: State):
    return "done" if state["supported"] else "no_answer"


# ---------- graph ----------
graph = StateGraph(State)
for name, fn in [("decide", decide), ("draft", draft), ("retrieve", retrieve),
                 ("grade_docs", grade_docs), ("generate", generate),
                 ("check_answer", check_answer), ("no_answer", no_answer)]:
    graph.add_node(name, fn)

graph.add_edge(START, "decide")
graph.add_conditional_edges("decide", after_decide, {
                            "draft": "draft", "retrieve": "retrieve"})
graph.add_edge("draft", END)
graph.add_edge("retrieve", "grade_docs")
graph.add_conditional_edges("grade_docs", after_grade, {
                            "generate": "generate", "no_answer": "no_answer"})
graph.add_conditional_edges("generate", after_generate, {
                            "check_answer": "check_answer", "done": END})
graph.add_conditional_edges("check_answer", after_check, {
                            "done": END, "no_answer": "no_answer"})
graph.add_edge("no_answer", END)
app = graph.compile()


def run(question: str):
    """Run the agent once. Returns (answer, list of nodes that ran)."""
    path, final = [], {}
    for step in app.stream({"question": question}):
        for node, update in step.items():
            path.append(node)
            final.update(update)
    return final["answer"], path


if __name__ == "__main__":
    for q in ["What is the longest a function is allowed to run?",
              "Create a serverless.yml for a Node.js function named hello with 512 MB memory and a 10 second timeout",
              "How do I bake sourdough bread?"]:
        answer, path = run(q)
        print(f"\nQ: {q}")
        print("  path:", " -> ".join(path))
        print("  A:", answer)
