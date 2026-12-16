"""Chunking strategies (Strategy pattern).

Both classes implement the ChunkingStrategy port. The one in use is chosen
with CHUNKING_STRATEGY in .env. Changing it is one of the two replacements
measured in RQ3.
"""
from app.domain.ports import ChunkingStrategy


class RecursiveChunking(ChunkingStrategy):
    """Splits on paragraphs, then lines, then sentences, then words, so that
    chunks keep whole sentences where possible. Uses LangChain's splitter."""

    name = "recursive"

    def __init__(self, chunk_size: int = 800, chunk_overlap: int = 120):
        from langchain_text_splitters import RecursiveCharacterTextSplitter

        self._splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            separators=["\n\n", "\n", ". ", " ", ""],
        )

    def split(self, text: str) -> list[str]:
        return self._splitter.split_text(text)


class FixedSizeChunking(ChunkingStrategy):
    """Cuts the text every chunk_size characters, with an overlap.
    Simple baseline with no external library."""

    name = "fixed"

    def __init__(self, chunk_size: int = 800, chunk_overlap: int = 120):
        if chunk_overlap >= chunk_size:
            raise ValueError("chunk_overlap must be smaller than chunk_size")
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

    def split(self, text: str) -> list[str]:
        text = " ".join(text.split())  # one line, single spaces
        pieces = []
        start = 0
        while start < len(text):
            pieces.append(text[start:start + self.chunk_size])
            start += self.chunk_size - self.chunk_overlap  # the next piece overlaps a bit
        return pieces


class PageChunking(ChunkingStrategy):
    """Keeps each PDF page as one chunk. Useful for slides, where one page
    usually contains one short, complete idea."""

    name = "page"

    def split(self, text: str) -> list[str]:
        text = " ".join(text.split())  # one line, single spaces
        return [text] if text else []
