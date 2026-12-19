import { useState } from "react";
import "./App.css";

const API = "http://127.0.0.1:8000";

async function post(path, body) {
  const res = await fetch(`${API}${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!res.ok) throw new Error(`Server error ${res.status}`);
  return res.json();
}

export default function App() {
  const [question, setQuestion] = useState("");
  const [messages, setMessages] = useState([]); // each: { role: "user" | "bot", text }
  const [pending, setPending] = useState(null); // a draft waiting for approval: { thread_id, draft }
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const addMessage = (role, text) => setMessages((m) => [...m, { role, text }]);

  async function send() {
    const q = question.trim();
    if (!q || loading || pending) return;
    setQuestion("");
    setError("");
    addMessage("user", q);
    setLoading(true);
    try {
      const data = await post("/ask", { question: q });
      if (data.status === "needs_approval") {
        setPending({ thread_id: data.thread_id, draft: data.draft });
      } else {
        addMessage("bot", data.answer);
      }
    } catch (e) {
      setError(e.message);
    }
    setLoading(false);
  }

  async function decide(decision) {
    setLoading(true);
    setError("");
    try {
      const data = await post("/approve", { thread_id: pending.thread_id, decision });
      addMessage("bot", data.answer);
      setPending(null);
    } catch (e) {
      setError(e.message);
    }
    setLoading(false);
  }

  return (
    <div className="app">
      <h1>DevPilot AI</h1>
      <p className="subtitle">Ask about Serverless, Terraform and AWS Lambda, or ask for a config.</p>

      <div className="chat">
        {messages.map((m, i) => (
          <div key={i} className={`msg ${m.role}`}>
            <pre>{m.text}</pre>
          </div>
        ))}

        {pending && (
          <div className="msg bot approval">
            <p>Here is the draft. Approve it?</p>
            <pre>{pending.draft}</pre>
            <button onClick={() => decide("yes")} disabled={loading}>Approve</button>
            <button onClick={() => decide("no")} disabled={loading} className="reject">Reject</button>
          </div>
        )}

        {loading && <p className="hint">Thinking...</p>}
        {error && <p className="error">{error}</p>}
      </div>

      <div className="input">
        <input
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && send()}
          placeholder="e.g. What is the maximum Lambda timeout?"
        />
        <button onClick={send} disabled={loading || !!pending}>Send</button>
      </div>
    </div>
  );
}