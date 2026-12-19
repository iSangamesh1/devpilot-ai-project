import uuid
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from langgraph.types import Command

# if your approval file has a different name, change this import
from agent_tool_human_approval import _stream

api = FastAPI(title="DevPilot AI")

# lets the React app (running on another port) call this API during local development
api.add_middleware(CORSMiddleware, allow_origins=[
                   "*"], allow_methods=["*"], allow_headers=["*"])


class Question(BaseModel):
    question: str


class Decision(BaseModel):
    thread_id: str
    decision: str          # "yes" or "no"


# Returns ok, to check the server is up
@api.get("/health")
def health():
    return {"status": "ok"}


# Takes a question. Returns the answer, or needs_approval with the draft and a thread_id
@api.post("/ask")
def ask(body: Question):
    thread_id = str(uuid.uuid4())
    answer, path, pending = _stream({"question": body.question}, thread_id)
    if pending:            # the agent drafted a config and is waiting for a human
        return {"status": "needs_approval", "thread_id": thread_id,
                "draft": pending["draft"], "path": path}
    return {"status": "done", "answer": answer, "path": path}


# Takes the thread_id and "yes" or "no", and returns the final answer
@api.post("/approve")
def approve(body: Decision):
    answer, path, _ = _stream(Command(resume=body.decision), body.thread_id)
    return {"status": "done", "answer": answer, "path": path}
