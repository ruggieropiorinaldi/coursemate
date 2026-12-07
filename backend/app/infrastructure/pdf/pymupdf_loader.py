"""PDF loader adapter based on PyMuPDF. Reads the text page by page so that
each chunk keeps its page number for the citations."""
from __future__ import annotations

from app.domain.entities import Page
from app.domain.ports import DocumentLoader


class PyMuPDFLoader(DocumentLoader):
    def load(self, path: str) -> list[Page]:
        import pymupdf

        pages: list[Page] = []
        with pymupdf.open(path) as pdf:
            for index, page in enumerate(pdf):
                text = page.get_text("text")
                if text and text.strip():
                    pages.append(Page(number=index + 1, text=text))
        return pages
