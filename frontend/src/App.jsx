import { useEffect, useState } from "react";
import { api, getToken, setToken } from "./api.js";
import Login from "./pages/Login.jsx";
import Courses from "./pages/Courses.jsx";
import Chat from "./pages/Chat.jsx";
import CourseAdmin from "./pages/CourseAdmin.jsx";

export default function App() {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(!!getToken());
  // view: { name: "courses" } | { name: "chat", course } | { name: "admin", course }
  const [view, setView] = useState({ name: "courses" });

  useEffect(() => {
    if (!getToken()) return;
    api
      .me()
      .then(setUser)
      .catch(() => setToken(null))
      .finally(() => setLoading(false));
  }, []);

  function logout() {
    setToken(null);
    setUser(null);
    setView({ name: "courses" });
  }

  if (loading) return <div className="center muted">Loading…</div>;
  if (!user) return <Login onLogin={setUser} />;

  return (
    <div className="app">
      <header className="topbar">
        <button className="brand" onClick={() => setView({ name: "courses" })}>
          CourseMate
        </button>
        <div className="topbar-right">
          <span className="muted">
            {user.full_name || user.email} · {user.role}
          </span>
          <button className="link" onClick={logout}>
            Log out
          </button>
        </div>
      </header>
      <main className="content">
        {view.name === "courses" && (
          <Courses
            user={user}
            onOpenChat={(course) => setView({ name: "chat", course })}
            onOpenAdmin={(course) => setView({ name: "admin", course })}
          />
        )}
        {view.name === "chat" && (
          <Chat course={view.course} onBack={() => setView({ name: "courses" })} />
        )}
        {view.name === "admin" && (
          <CourseAdmin course={view.course} onBack={() => setView({ name: "courses" })} />
        )}
      </main>
    </div>
  );
}
