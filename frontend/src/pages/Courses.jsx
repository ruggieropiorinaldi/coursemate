import { useEffect, useState } from "react";
import { api } from "../api.js";

export default function Courses({ user, onOpenChat, onOpenAdmin }) {
  const [courses, setCourses] = useState([]);
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [error, setError] = useState("");

  const load = () => api.courses().then(setCourses).catch((e) => setError(e.message));
  useEffect(() => {
    load();
  }, []);

  async function create(e) {
    e.preventDefault();
    setError("");
    try {
      await api.createCourse(name, description);
      setName("");
      setDescription("");
      load();
    } catch (err) {
      setError(err.message);
    }
  }

  const isTeacher = user.role === "teacher";

  return (
    <div>
      <h2>Courses</h2>
      {error && <div className="error">{error}</div>}
      {courses.length === 0 && <p className="muted">No courses yet.</p>}
      <div className="grid">
        {courses.map((c) => (
          <div key={c.id} className="card course">
            <h3>{c.name}</h3>
            <p className="muted">{c.description || "No description"}</p>
            <div className="row">
              <button className="primary" onClick={() => onOpenChat(c)}>
                Ask questions
              </button>
              {isTeacher && c.teacher_id === user.id && (
                <button onClick={() => onOpenAdmin(c)}>Manage</button>
              )}
            </div>
          </div>
        ))}
      </div>

      {isTeacher && (
        <form className="card new-course" onSubmit={create}>
          <h3>New course</h3>
          <label>
            Name
            <input required value={name} onChange={(e) => setName(e.target.value)} />
          </label>
          <label>
            Description
            <input value={description} onChange={(e) => setDescription(e.target.value)} />
          </label>
          <button className="primary">Create course</button>
        </form>
      )}
    </div>
  );
}
