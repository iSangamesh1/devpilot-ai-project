import uuid
from langgraph.graph import StateGraph, START, END
from langgraph.types import interrupt, Command
from langgraph.checkpoint.memory import MemorySaver

# from agent_with_tool
from agent_with_tool import (State, decide, draft, retrieve, grade_docs, generate,
                             check_answer, no_answer, after_decide, after_grade,
                             after_generate, after_check)

# decide → draft → approve (PAUSE: waits for yes/no) → END

# interrupt(...) inside the approve node stops the graph and hands the draft to you.
# A checkpointer (MemorySaver) saves the graph's state at the pause.
# Command(resume="yes") with the same thread_id continues from where it stopped. The thread id is like a conversation id.


def approve(state: State):
    """Pause here and wait for a human to say yes or no."""
    decision = interrupt({"draft": state["answer"]})
    if str(decision).strip().lower().startswith("y"):
        return {"answer": state["answer"]}
    return {"answer": "Draft rejected. No config was returned."}


graph = StateGraph(State)
for name, fn in [("decide", decide), ("draft", draft), ("approve", approve),
                 ("retrieve", retrieve), ("grade_docs",
                                          grade_docs), ("generate", generate),
                 ("check_answer", check_answer), ("no_answer", no_answer)]:
    graph.add_node(name, fn)

graph.add_edge(START, "decide")
graph.add_conditional_edges("decide", after_decide, {
                            "draft": "draft", "retrieve": "retrieve"})
# new: drafts must be approved
graph.add_edge("draft", "approve")
graph.add_edge("approve", END)
graph.add_edge("retrieve", "grade_docs")
graph.add_conditional_edges("grade_docs", after_grade, {
                            "generate": "generate", "no_answer": "no_answer"})
graph.add_conditional_edges("generate", after_generate, {
                            "check_answer": "check_answer", "done": END})
graph.add_conditional_edges("check_answer", after_check, {
                            "done": END, "no_answer": "no_answer"})
graph.add_edge("no_answer", END)

# the checkpointer saves the state at the pause, so we can resume later
app = graph.compile(checkpointer=MemorySaver())


def _stream(inputs, thread_id):
    config = {"configurable": {"thread_id": thread_id}}
    path, pending = [], None
    for step in app.stream(inputs, config):
        for node, update in step.items():
            if node == "__interrupt__":
                # what the node is asking the human
                pending = update[0].value
            else:
                path.append(node)
    answer = app.get_state(config).values.get("answer")
    return answer, path, pending


def run(question):
    """No human available (used by evals): a draft just stays waiting."""
    answer, path, pending = _stream({"question": question}, str(uuid.uuid4()))
    return ("[draft waiting for approval]" if pending else answer), path


if __name__ == "__main__":
    q = "Create a serverless.yml for a Node.js function named hello with 512 MB memory and a 10 second timeout"
    answer, path, pending = _stream({"question": q}, "demo")
    print("path so far:", " -> ".join(path))

    if pending:                                         # the graph is paused at 'approve'
        print("\nDRAFT:\n" + pending["draft"])
        decision = input("\nApprove this config? (yes/no): ")
        # same thread_id = continue
        answer, path2, _ = _stream(Command(resume=decision), "demo")
        print("path after your reply:", " -> ".join(path2))

    print("\nFINAL ANSWER:\n" + answer)
