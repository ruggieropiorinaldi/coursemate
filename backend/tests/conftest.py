import pytest
from fastapi.testclient import TestClient

from app.api.container import Container
from app.config import Settings
from app.infrastructure.chunking.strategies import RecursiveChunking
from app.infrastructure.vectorstore.chroma import InMemoryVectorStore
from app.main import create_app
from tests.fakes import FakeEmbeddings, FakeLLM, FakeLoader

PAGES = [
    "The Observer pattern defines a one-to-many dependency between objects. "
    "When the subject changes state, all its observers are notified.",
    "The Strategy pattern defines a family of algorithms, puts each one in a class "
    "and makes them interchangeable at run time.",
]


@pytest.fixture
def settings(tmp_path):
    return Settings(
        database_url=f"sqlite:///{tmp_path}/test.db",
        upload_dir=str(tmp_path / "uploads"),
        jwt_secret="test-secret-with-at-least-32-characters",
        relevance_threshold=0.3,
        teacher_email="teacher@test.it",
        teacher_password="teacher123",
    )


@pytest.fixture
def fake_llm():
    return FakeLLM()


@pytest.fixture
def container(settings, fake_llm):
    return Container(
        settings,
        llm=fake_llm,
        embeddings=FakeEmbeddings(),
        vector_store=InMemoryVectorStore(),
        chunking=RecursiveChunking(300, 50),
        loader=FakeLoader(PAGES),
    )


@pytest.fixture
def client(settings, container):
    return TestClient(create_app(settings, container))


def login(client, email, password):
    r = client.post("/api/auth/login", data={"username": email, "password": password})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


@pytest.fixture
def teacher(client):
    return login(client, "teacher@test.it", "teacher123")


@pytest.fixture
def student(client):
    client.post("/api/auth/register",
                json={"email": "student@test.it", "password": "student123", "full_name": "S"})
    return login(client, "student@test.it", "student123")
