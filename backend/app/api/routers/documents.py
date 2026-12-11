"""Endpoints for the PDF documents of a course (teacher only, except the list)."""
from fastapi import APIRouter, BackgroundTasks, Depends, File, HTTPException, UploadFile

from app.api.deps import current_teacher, current_user, get_course_service, get_ingestion_service
from app.api.schemas import DocumentOut
from app.application.course_service import CourseService, NotFound, PermissionDenied
from app.application.ingestion_service import IngestionService
from app.domain.entities import Document, User

router = APIRouter(prefix="/api/courses/{course_id}/documents", tags=["documents"])

MAX_UPLOAD_MB = 50


def to_document_out(d: Document) -> DocumentOut:
    """Converts a domain Document into the JSON answer of the API."""
    return DocumentOut(id=d.id, course_id=d.course_id, filename=d.filename,
                       status=d.status.value, pages=d.pages, chunks=d.chunks,
                       error=d.error, uploaded_at=d.uploaded_at)


def check_owner_or_error(courses: CourseService, user: User, course_id: int):
    """Stops the request unless the user is the teacher who owns the course."""
    try:
        courses.check_owner(user, course_id)
    except NotFound as e:
        raise HTTPException(404, str(e))
    except PermissionDenied as e:
        raise HTTPException(403, str(e))


@router.get("", response_model=list[DocumentOut])
def list_documents(course_id: int, user: User = Depends(current_user),
                   ingestion: IngestionService = Depends(get_ingestion_service)):
    return [to_document_out(d) for d in ingestion.documents.list_by_course(course_id)]


@router.post("", response_model=DocumentOut, status_code=202)
async def upload_document(course_id: int, background: BackgroundTasks,
                          file: UploadFile = File(...),
                          teacher: User = Depends(current_teacher),
                          courses: CourseService = Depends(get_course_service),
                          ingestion: IngestionService = Depends(get_ingestion_service)):
    """Saves the PDF with status UPLOADED and answers at once (202 Accepted).
    The indexing runs afterwards as a background task."""
    check_owner_or_error(courses, teacher, course_id)
    if not (file.filename or "").lower().endswith(".pdf"):
        raise HTTPException(400, "Only PDF files are accepted")
    content = await file.read()
    if len(content) > MAX_UPLOAD_MB * 1024 * 1024:
        raise HTTPException(413, f"The file is larger than {MAX_UPLOAD_MB} MB")

    document = ingestion.register_upload(course_id, file.filename or "document.pdf", content)
    background.add_task(ingestion.index, document.id)  # runs after the answer is sent
    return to_document_out(document)


@router.post("/{document_id}/reindex", response_model=DocumentOut, status_code=202)
def reindex_document(course_id: int, document_id: int, background: BackgroundTasks,
                     teacher: User = Depends(current_teacher),
                     courses: CourseService = Depends(get_course_service),
                     ingestion: IngestionService = Depends(get_ingestion_service)):
    check_owner_or_error(courses, teacher, course_id)
    document = ingestion.reindex(document_id)
    if document is None or document.course_id != course_id:
        raise HTTPException(404, "Document not found")
    background.add_task(ingestion.index, document_id)
    return to_document_out(document)


@router.delete("/{document_id}", status_code=204)
def delete_document(course_id: int, document_id: int,
                    teacher: User = Depends(current_teacher),
                    courses: CourseService = Depends(get_course_service),
                    ingestion: IngestionService = Depends(get_ingestion_service)):
    check_owner_or_error(courses, teacher, course_id)
    document = ingestion.documents.get(document_id)
    if document is None or document.course_id != course_id:
        raise HTTPException(404, "Document not found")
    ingestion.delete(document_id)
