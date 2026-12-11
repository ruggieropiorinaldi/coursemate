"""SQL repositories (Repository pattern).

They hide SQLAlchemy behind simple methods (add, get, list_by_course, ...).
The rest of the code never writes SQL: it only calls these methods and gets
back domain objects (User, Course, Document, Interaction), not database rows.

How a method works:
    with self.sessions() as s:          -> opens a short connection to the database
        row = s.get(DocumentRow, id)    -> reads one row of the "documents" table
        return row_to_document(row)     -> converts the row into a domain Document
"sessions.begin()" is used when the method writes: it saves (commits) at the end.
"""
from sqlalchemy import select
from sqlalchemy.orm import sessionmaker

from app.domain.entities import (
    Course,
    Document,
    DocumentStatus,
    Interaction,
    Role,
    User,
)
from app.domain.ports import (
    CourseRepository,
    DocumentRepository,
    InteractionRepository,
    UserRepository,
)

from .models import CourseRow, DocumentRow, InteractionRow, UserRow


# ---- Conversions: database row -> domain object ------------------------------------
def row_to_user(r: UserRow) -> User:
    return User(id=r.id, email=r.email, password_hash=r.password_hash, role=Role(r.role),
                full_name=r.full_name)


def row_to_course(r: CourseRow) -> Course:
    return Course(id=r.id, name=r.name, description=r.description, teacher_id=r.teacher_id)


def row_to_document(r: DocumentRow) -> Document:
    return Document(id=r.id, course_id=r.course_id, filename=r.filename, path=r.path,
                    status=DocumentStatus(r.status), pages=r.pages, chunks=r.chunks,
                    error=r.error, uploaded_at=r.uploaded_at)


def row_to_interaction(r: InteractionRow) -> Interaction:
    return Interaction(id=r.id, course_id=r.course_id, user_id=r.user_id, question=r.question,
                       answer=r.answer, answered_from_material=r.answered_from_material,
                       latency_ms=r.latency_ms, useful=r.useful, created_at=r.created_at)


class SqlUserRepository(UserRepository):
    def __init__(self, sessions: sessionmaker):
        self.sessions = sessions

    def add(self, user: User) -> User:
        with self.sessions.begin() as s:
            row = UserRow(email=user.email, password_hash=user.password_hash,
                          role=user.role.value, full_name=user.full_name)
            s.add(row)
            s.flush()  # asks the database to give the new row its id
            return row_to_user(row)

    def get(self, user_id: int) -> User | None:
        with self.sessions() as s:
            row = s.get(UserRow, user_id)
            return row_to_user(row) if row else None

    def get_by_email(self, email: str) -> User | None:
        with self.sessions() as s:
            row = s.scalar(select(UserRow).where(UserRow.email == email))
            return row_to_user(row) if row else None


class SqlCourseRepository(CourseRepository):
    def __init__(self, sessions: sessionmaker):
        self.sessions = sessions

    def add(self, course: Course) -> Course:
        with self.sessions.begin() as s:
            row = CourseRow(name=course.name, description=course.description,
                            teacher_id=course.teacher_id)
            s.add(row)
            s.flush()  # asks the database to give the new row its id
            return row_to_course(row)

    def get(self, course_id: int) -> Course | None:
        with self.sessions() as s:
            row = s.get(CourseRow, course_id)
            return row_to_course(row) if row else None

    def list_all(self) -> list[Course]:
        with self.sessions() as s:
            return [row_to_course(r) for r in s.scalars(select(CourseRow).order_by(CourseRow.name))]


class SqlDocumentRepository(DocumentRepository):
    def __init__(self, sessions: sessionmaker):
        self.sessions = sessions

    def add(self, document: Document) -> Document:
        with self.sessions.begin() as s:
            row = DocumentRow(course_id=document.course_id, filename=document.filename,
                              path=document.path, status=document.status.value,
                              pages=document.pages, chunks=document.chunks,
                              uploaded_at=document.uploaded_at)
            s.add(row)
            s.flush()  # asks the database to give the new row its id
            return row_to_document(row)

    def get(self, document_id: int) -> Document | None:
        with self.sessions() as s:
            row = s.get(DocumentRow, document_id)
            return row_to_document(row) if row else None

    def list_by_course(self, course_id: int) -> list[Document]:
        with self.sessions() as s:
            rows = s.scalars(select(DocumentRow).where(DocumentRow.course_id == course_id)
                             .order_by(DocumentRow.uploaded_at.desc()))
            return [row_to_document(r) for r in rows]

    def update_status(self, document_id: int, status: DocumentStatus, *, pages=None,
                      chunks=None, error=None):
        with self.sessions.begin() as s:
            row = s.get(DocumentRow, document_id)
            if row is None:
                return
            row.status = status.value
            if pages is not None:
                row.pages = pages
            if chunks is not None:
                row.chunks = chunks
            row.error = error

    def delete(self, document_id: int):
        with self.sessions.begin() as s:
            row = s.get(DocumentRow, document_id)
            if row:
                s.delete(row)


class SqlInteractionRepository(InteractionRepository):
    def __init__(self, sessions: sessionmaker):
        self.sessions = sessions

    def add(self, interaction: Interaction) -> Interaction:
        with self.sessions.begin() as s:
            row = InteractionRow(course_id=interaction.course_id, user_id=interaction.user_id,
                                 question=interaction.question, answer=interaction.answer,
                                 answered_from_material=interaction.answered_from_material,
                                 latency_ms=interaction.latency_ms, useful=interaction.useful)
            s.add(row)
            s.flush()  # asks the database to give the new row its id
            return row_to_interaction(row)

    def get(self, interaction_id: int) -> Interaction | None:
        with self.sessions() as s:
            row = s.get(InteractionRow, interaction_id)
            return row_to_interaction(row) if row else None

    def set_feedback(self, interaction_id: int, useful: bool):
        with self.sessions.begin() as s:
            row = s.get(InteractionRow, interaction_id)
            if row:
                row.useful = useful

    def list_by_course(self, course_id: int) -> list[Interaction]:
        with self.sessions() as s:
            rows = s.scalars(select(InteractionRow).where(InteractionRow.course_id == course_id)
                             .order_by(InteractionRow.created_at.desc()))
            return [row_to_interaction(r) for r in rows]
