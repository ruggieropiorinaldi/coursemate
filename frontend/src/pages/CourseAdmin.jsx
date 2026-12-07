import { useEffect, useState } from "react";
import { api } from "../api.js";

export default function CourseAdmin({ course, onBack }) {
  const [docs, setDocs] = useState([]);
  const [stats, setStats] = useState(null);
  const [error, setError] = useState("");
  const [uploading, setUploading] = useState(false);

  const load = () => {
    api.documents(course.id).then(setDocs).catch((e) => setError(e.message));
    api.stats(course.id).then(setStats).catch(() => {});
  };

  useEffect(load, [course.id]);

  // While a document is being indexed, check its status every 3 seconds.
  useEffect(() => {
    const pending = docs.some((d) => d.status === "UPLOADED" || d.status === "INDEXING");
    if (!pending) return;
    const t = setInterval(() => api.documents(course.id).then(setDocs).catch(() => {}), 3000);
    return () => clearInterval(t);
  }, [docs, course.id]);

  async function upload(e) {
    const files = Array.from(e.target.files || []);
    e.target.value = "";
    setError("");
    setUploading(true);
    try {
      for (const f of files) await api.upload(course.id, f);
    } catch (err) {
      setError(err.message);
    } finally {
      setUploading(false);
      load();
    }
  }

  async function act(fn) {
    setError("");
    try {
      await fn();
    } catch (err) {
      setError(err.message);
    }
    load();
  }

  return (
    <div>
      <div className="row space">
        <h2>Manage · {course.name}</h2>
        <button className="link" onClick={onBack}>
          ← All courses
        </button>
      </div>
      {error && <div className="error">{error}</div>}

      <section className="card">
        <div className="row space">
          <h3>Documents</h3>
          <label className="upload primary">
            {uploading ? "Uploading…" : "Upload PDF"}
            <input type="file" accept="application/pdf" multiple onChange={upload} hidden />
          </label>
        </div>
        {docs.length === 0 ? (
          <p className="muted">No documents yet. Upload the slides or notes of the course.</p>
        ) : (
          <table>
            <thead>
              <tr>
                <th>File</th>
                <th>Status</th>
                <th>Pages</th>
                <th>Chunks</th>
                <th />
              </tr>
            </thead>
            <tbody>
              {docs.map((d) => (
                <tr key={d.id}>
                  <td>{d.filename}</td>
                  <td>
                    <span className={`status ${d.status}`}>{d.status}</span>
                    {d.error && <div className="error small">{d.error}</div>}
                  </td>
                  <td>{d.pages}</td>
                  <td>{d.chunks}</td>
                  <td className="actions">
                    <button className="link" onClick={() => act(() => api.reindex(course.id, d.id))}>
                      Index again
                    </button>
                    <button
                      className="link danger"
                      onClick={() => act(() => api.removeDocument(course.id, d.id))}
                    >
                      Remove
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </section>

      {stats && (
        <section className="card">
          <h3>Question statistics</h3>
          <div className="stats">
            <div><strong>{stats.questions}</strong><span>questions</span></div>
            <div><strong>{stats.answered_from_material}</strong><span>answered</span></div>
            <div><strong>{stats.refused}</strong><span>not in material</span></div>
            <div><strong>{(stats.median_latency_ms / 1000).toFixed(1)} s</strong><span>median time</span></div>
            <div><strong>{stats.rated_useful}</strong><span>rated useful</span></div>
            <div><strong>{stats.rated_not_useful}</strong><span>rated not useful</span></div>
          </div>
          {stats.not_useful.length > 0 && (
            <>
              <h4>Answers rated as not useful</h4>
              <ul className="not-useful">
                {stats.not_useful.map((i) => (
                  <li key={i.id}>
                    <strong>Q:</strong> {i.question}
                    <div className="muted">
                      <strong>A:</strong> {i.answer}
                    </div>
                  </li>
                ))}
              </ul>
            </>
          )}
        </section>
      )}
    </div>
  );
}
