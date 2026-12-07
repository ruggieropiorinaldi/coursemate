"""Integration tests of the REST API (real SQL repositories on SQLite,
fake LLM and embeddings)."""
from tests.conftest import PAGES


def _course(client, teacher):
    r = client.post("/api/courses", json={"name": "SAPD", "description": "Patterns"}, headers=teacher)
    assert r.status_code == 201, r.text
    return r.json()["id"]


def _upload(client, teacher, course_id):
    return client.post(f"/api/courses/{course_id}/documents", headers=teacher,
                       files={"file": ("slides.pdf", b"%PDF-1.4 fake", "application/pdf")})


def test_login_and_me(client, teacher, student):
    assert client.get("/api/auth/me", headers=teacher).json()["role"] == "teacher"
    assert client.get("/api/auth/me", headers=student).json()["role"] == "student"
    assert client.get("/api/auth/me").status_code == 401


def test_student_cannot_create_course_or_upload(client, teacher, student):
    assert client.post("/api/courses", json={"name": "X"}, headers=student).status_code == 403
    course_id = _course(client, teacher)
    assert _upload(client, student, course_id).status_code == 403


def test_other_teacher_cannot_upload(client, container, teacher):
    from app.domain.entities import Role
    container.auth_service.register("t2@test.it", "teacher456", "T2", Role.TEACHER)
    from tests.conftest import login
    other = login(client, "t2@test.it", "teacher456")
    course_id = _course(client, teacher)
    assert _upload(client, other, course_id).status_code == 403


def test_full_flow_upload_index_ask_feedback_stats(client, teacher, student, fake_llm):
    course_id = _course(client, teacher)

    r = _upload(client, teacher, course_id)
    assert r.status_code == 202
    assert r.json()["status"] == "UPLOADED"

    # TestClient runs background tasks before returning, so indexing is done
    docs = client.get(f"/api/courses/{course_id}/documents", headers=student).json()
    assert docs[0]["status"] == "READY"
    assert docs[0]["pages"] == len(PAGES)

    r = client.post(f"/api/courses/{course_id}/ask", headers=student,
                    json={"question": "What does the Observer pattern notify when the subject changes?"})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["answered_from_material"] is True
    assert body["citations"][0]["filename"] == "slides.pdf"
    assert body["citations"][0]["page"] == 1

    r = client.post(f"/api/courses/{course_id}/ask", headers=student,
                    json={"question": "Which team won the football championship?"})
    assert r.json()["answered_from_material"] is False

    iid = body["interaction_id"]
    assert client.post(f"/api/interactions/{iid}/feedback", json={"useful": False},
                       headers=teacher).status_code == 403  # not his answer
    assert client.post(f"/api/interactions/{iid}/feedback", json={"useful": False},
                       headers=student).status_code == 204

    stats = client.get(f"/api/courses/{course_id}/stats", headers=teacher).json()
    assert stats["questions"] == 2
    assert stats["refused"] == 1
    assert stats["rated_not_useful"] == 1
    assert client.get(f"/api/courses/{course_id}/stats", headers=student).status_code == 403


def test_delete_document_removes_chunks(client, teacher, student):
    course_id = _course(client, teacher)
    doc_id = _upload(client, teacher, course_id).json()["id"]
    assert client.delete(f"/api/courses/{course_id}/documents/{doc_id}", headers=teacher).status_code == 204
    r = client.post(f"/api/courses/{course_id}/ask", headers=student,
                    json={"question": "What does the Observer pattern notify?"})
    assert r.json()["answered_from_material"] is False


def test_non_pdf_is_rejected(client, teacher):
    course_id = _course(client, teacher)
    r = client.post(f"/api/courses/{course_id}/documents", headers=teacher,
                    files={"file": ("notes.txt", b"hello", "text/plain")})
    assert r.status_code == 400
