import { useEffect, useRef, useState } from "react";
import { api } from "../api.js";

export default function Chat({ course, onBack }) {
  const [messages, setMessages] = useState([]);
  const [question, setQuestion] = useState("");
  const [busy, setBusy] = useState(false);
  const endRef = useRef(null);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, busy]);

  async function send(e) {
    e.preventDefault();
    const q = question.trim();
    if (!q || busy) return;
    setQuestion("");
    setMessages((m) => [...m, { role: "user", text: q }]);
    setBusy(true);
    try {
      const a = await api.ask(course.id, q);
      setMessages((m) => [...m, { role: "assistant", ...a }]);
    } catch (err) {
      setMessages((m) => [...m, { role: "error", text: err.message }]);
    } finally {
      setBusy(false);
    }
  }

  async function rate(index, useful) {
    const msg = messages[index];
    try {
      await api.feedback(msg.interaction_id, useful);
      setMessages((m) => m.map((x, i) => (i === index ? { ...x, rated: useful } : x)));
    } catch {
      /* rating is optional */
    }
  }

  return (
    <div className="chat">
      <div className="row space">
        <h2>{course.name}</h2>
        <button className="link" onClick={onBack}>
          ← All courses
        </button>
      </div>

      <div className="messages">
        {messages.length === 0 && (
          <p className="muted">
            Ask a question about the material of this course. Each answer shows the file and
            page it comes from.
          </p>
        )}
        {messages.map((m, i) => (
          <div key={i} className={`msg ${m.role}`}>
            <div className="bubble">{m.text ?? m.answer}</div>
            {m.role === "assistant" && (
              <>
                {m.citations?.length > 0 && (
                  <ul className="citations">
                    {m.citations.map((c, j) => (
                      <li key={j}>
                        <strong>
                          [{j + 1}] {c.filename}, page {c.page}
                        </strong>
                        <span className="muted"> · relevance {c.score.toFixed(2)}</span>
                        <div className="extract">{c.extract}</div>
                      </li>
                    ))}
                  </ul>
                )}
                <div className="meta muted">
                  {m.answered_from_material ? "From the course material" : "Not found in the material"}
                  {" · "}
                  {(m.latency_ms / 1000).toFixed(1)} s
                  {m.interaction_id && (
                    <span className="rate">
                      {m.rated === undefined ? (
                        <>
                          Useful?
                          <button className="link" onClick={() => rate(i, true)}>
                            Yes
                          </button>
                          <button className="link" onClick={() => rate(i, false)}>
                            No
                          </button>
                        </>
                      ) : (
                        <span>Thanks for the feedback</span>
                      )}
                    </span>
                  )}
                </div>
              </>
            )}
          </div>
        ))}
        {busy && <div className="msg assistant"><div className="bubble muted">Thinking…</div></div>}
        <div ref={endRef} />
      </div>

      <form className="ask" onSubmit={send}>
        <input
          placeholder="Write your question…"
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          disabled={busy}
        />
        <button className="primary" disabled={busy || !question.trim()}>
          Send
        </button>
      </form>
    </div>
  );
}
