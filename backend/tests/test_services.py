"""Unit tests of the application layer with fake adapters."""
from app.application.ingestion_pipeline import PdfIngestionPipeline
from app.application.rag_service import RAGService
from app.application import prompts
from app.domain.entities import Chunk, Document, DocumentStatus
from app.domain.events import DocumentStatusChanged, DocumentStatusObserver, DocumentStatusPublisher
from app.infrastructure.chunking.strategies import FixedSizeChunking, RecursiveChunking
from app.infrastructure.vectorstore.chroma import InMemoryVectorStore
from tests.fakes import FakeEmbeddings, FakeLLM, FakeLoader


class MemoryInteractions:
    def __init__(self):
        self.items = []

    def add(self, interaction):
        interaction.id = len(self.items) + 1
        self.items.append(interaction)
        return interaction


class Recorder(DocumentStatusObserver):
    def __init__(self):
        self.events: list[DocumentStatusChanged] = []

    def on_status_changed(self, event):
        self.events.append(event)


def _store_with(text: str, course_id: int = 1):
    store, emb = InMemoryVectorStore(), FakeEmbeddings()
    chunk = Chunk(id="c1", course_id=course_id, document_id=1, filename="slides.pdf", page=3,
                  text=text)
    store.add([chunk], emb.embed([text]))
    return store, emb


def test_rag_answers_with_citations_when_relevant():
    store, emb = _store_with("The Strategy pattern makes algorithms interchangeable.")
    llm = FakeLLM("Strategy makes algorithms interchangeable [1]")
    rag = RAGService(llm, emb, store, MemoryInteractions(), top_k=3, relevance_threshold=0.3)

    answer = rag.ask(1, 7, "What does the Strategy pattern do with algorithms?")

    assert answer.answered_from_material
    assert answer.citations[0].filename == "slides.pdf"
    assert answer.citations[0].page == 3
    assert "slides.pdf, page 3" in llm.calls[0][1]  # the passage was in the prompt
    assert answer.interaction_id == 1


def test_rag_refuses_when_nothing_is_relevant():
    store, emb = _store_with("The Strategy pattern makes algorithms interchangeable.")
    llm = FakeLLM()
    rag = RAGService(llm, emb, store, MemoryInteractions(), relevance_threshold=0.3)

    answer = rag.ask(1, 7, "Who won the football world cup?")

    assert not answer.answered_from_material
    assert answer.text == prompts.NOT_IN_MATERIAL
    assert llm.calls == []  # the LLM is not even called


def test_rag_only_searches_the_given_course():
    store, emb = _store_with("Observer notifies all observers", course_id=2)
    rag = RAGService(FakeLLM(), emb, store, MemoryInteractions(), relevance_threshold=0.1)
    assert not rag.ask(1, 7, "What does Observer notify?").answered_from_material


def test_pipeline_template_method_and_observer():
    publisher, recorder = DocumentStatusPublisher(), Recorder()
    publisher.subscribe(recorder)
    store = InMemoryVectorStore()
    pipeline = PdfIngestionPipeline(publisher, FakeLoader(["page one text", "page two text"]),
                                    RecursiveChunking(100, 10), FakeEmbeddings(), store)

    pipeline.run(Document(id=5, course_id=1, filename="a.pdf", path="x"))

    statuses = [e.status for e in recorder.events]
    assert statuses == [DocumentStatus.INDEXING, DocumentStatus.READY]
    assert recorder.events[-1].pages == 2 and recorder.events[-1].chunks == 2
    assert {r.chunk.page for r in store.search(1, FakeEmbeddings().embed(["page text"])[0], 5)} == {1, 2}


def test_pipeline_failure_is_published():
    publisher, recorder = DocumentStatusPublisher(), Recorder()
    publisher.subscribe(recorder)
    pipeline = PdfIngestionPipeline(publisher, FakeLoader(fail=True), RecursiveChunking(),
                                    FakeEmbeddings(), InMemoryVectorStore())
    pipeline.run(Document(id=5, course_id=1, filename="a.pdf", path="x"))
    assert recorder.events[-1].status == DocumentStatus.FAILED
    assert "cannot read" in recorder.events[-1].error


def test_chunking_strategies_are_interchangeable():
    text = "word " * 500
    for strategy in (RecursiveChunking(200, 20), FixedSizeChunking(200, 20)):
        pieces = strategy.split(text)
        assert len(pieces) > 1
        assert all(len(p) <= 200 for p in pieces)
