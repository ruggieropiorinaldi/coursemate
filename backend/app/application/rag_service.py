"""RAG service (Facade).

RAGService.ask() is the one simple call the API layer uses. It hides the
steps behind it: embedding the question, retrieval, the relevance threshold,
the prompt, the LLM call, the citations and the interaction log.
The LLM, embedding model and vector store arrive through the constructor
(Dependency Injection), so the service does not know which ones are used.
"""
import time

from app.application import prompts
from app.domain.entities import Answer, Citation, Interaction, RetrievedChunk
from app.domain.ports import EmbeddingProvider, InteractionRepository, LLMProvider, VectorStore


class RAGService:
    def __init__(
        self,
        llm: LLMProvider,
        embeddings: EmbeddingProvider,
        vector_store: VectorStore,
        interactions: InteractionRepository,
        top_k: int = 4,
        relevance_threshold: float = 0.5,
    ):
        self.llm = llm
        self.embeddings = embeddings
        self.vector_store = vector_store
        self.interactions = interactions
        self.top_k = top_k
        self.relevance_threshold = relevance_threshold

    # ------------------------------------------------------------------ facade
    def ask(self, course_id: int, user_id: int, question: str) -> Answer:
        start = time.perf_counter()

        # 1. Find the passages of this course that are most similar to the question
        retrieved = self._retrieve(course_id, question)

        # 2. Keep only the passages that are relevant enough
        relevant = [r for r in retrieved if r.score >= self.relevance_threshold]

        # 3. Nothing relevant: say so, without calling the LLM.
        #    Otherwise: the LLM writes the answer from the passages.
        if not relevant:
            answer = Answer(text=prompts.NOT_IN_MATERIAL, citations=[], answered_from_material=False)
        else:
            text = self._generate(question, relevant)
            answer = Answer(
                text=text,
                citations=[self._to_citation(r) for r in relevant],
                answered_from_material=True,
            )

        # 4. Measure the time and save the interaction (statistics, evaluation)
        answer.latency_ms = int((time.perf_counter() - start) * 1000)
        saved = self.interactions.add(
            Interaction(
                id=None,
                course_id=course_id,
                user_id=user_id,
                question=question,
                answer=answer.text,
                answered_from_material=answer.answered_from_material,
                latency_ms=answer.latency_ms,
            )
        )
        answer.interaction_id = saved.id
        return answer

    def ask_without_retrieval(self, question: str) -> Answer:
        """Same LLM, no RAG. Used only by the evaluation (RQ2)."""
        start = time.perf_counter()
        text = self.llm.generate(prompts.NO_RAG_SYSTEM_PROMPT, question)
        return Answer(
            text=text,
            citations=[],
            answered_from_material=False,
            latency_ms=int((time.perf_counter() - start) * 1000),
        )

    # ------------------------------------------------------------------ steps
    def _retrieve(self, course_id: int, question: str) -> list[RetrievedChunk]:
        vector = self.embeddings.embed([question])[0]
        return self.vector_store.search(course_id, vector, self.top_k)

    def _generate(self, question: str, relevant: list[RetrievedChunk]) -> str:
        context = prompts.format_context(
            [
                (i + 1, r.chunk.filename, r.chunk.page, r.chunk.text)
                for i, r in enumerate(relevant)
            ]
        )
        user_prompt = prompts.USER_TEMPLATE.format(context=context, question=question)
        return self.llm.generate(prompts.SYSTEM_PROMPT, user_prompt).strip()

    @staticmethod
    def _to_citation(r: RetrievedChunk) -> Citation:
        extract = r.chunk.text if len(r.chunk.text) <= 300 else r.chunk.text[:297] + "..."
        return Citation(
            filename=r.chunk.filename, page=r.chunk.page, extract=extract, score=round(r.score, 3)
        )
