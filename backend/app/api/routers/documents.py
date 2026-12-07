from fastapi import APIRouter, BackgroundTasks, Depends, File, HTTPException, UploadFile, status

from app.api.deps import current_teacher, current_user, get_course_service, get_ingestion_service
from app.api.schemas import DocumentOut
from app.application.course_service import CourseService, NotFound, PermissionDenied
from app.application.ingestion_service import IngestionService
from app.domain.entities import Document, User

router = APIRouter(prefix="/api/courses/{course_id}/documents", tags=["documents"])

MAX_UPLOAD_MB = 50


def _out(d: Document) -> DocumentOut:
    return DocumentOut(id=d.id, course_id=d.course_id, filename=d.filename, status=d.status.value,  # type: ignore[arg-type]
                       pages=d.pages, chunks=d.chunks, error=d.error, uploaded_at=d.uploaded_at)


def _owner(svc: CourseService, user: User, course_id: int) -> None:
    try:
        svc.check_owner(user, course_id)
    except NotFound as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(exc)) from exc
    except PermissionDenied as exc:
        raise HTTPException(status.HTTP_403_FORBIDDEN, str(exc)) from exc


@router.get("", response_model=list[DocumentOut])
def list_documents(course_id: int, _: User = Depends(current_user),
                   ingestion: IngestionService = Depends(get_ingestion_service)):
    return [_out(d) for d in ingestion.documents.list_by_course(course_id)]


@router.post("", response_model=DocumentOut, status_code=202)
async def upload_document(course_id: int, background: BackgroundTasks,
                          file: UploadFile = File(...),
                          teacher: User = Depends(current_teacher),
                          courses: CourseService = Depends(get_course_service),
                          ingestion: IngestionService = Depends(get_ingestion_service)):
    """Saves the PDF with status UPLOADED and answers at once.
    Indexing runs as a background task."""
    _owner(courses, teacher, course_id)
    if not (file.filename or "").lower().endswith(".pdf"):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Only PDF files are accepted")
    content = await file.read()
    if len(content) > MAX_UPLOAD_MB * 1024 * 1024:
        raise HTTPException(status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                            f"The file is larger than {MAX_UPLOAD_MB} MB")
    document = ingestion.register_upload(course_id, file.filename or "document.pdf", content)
    background.add_task(ingestion.index, document.id)
    return _out(document)


@router.post("/{document_id}/reindex", response_model=DocumentOut, status_code=202)
def reindex_document(course_id: int, document_id: int, background: BackgroundTasks,
                     teacher: User = Depends(current_teacher),
                     courses: CourseService = Depends(get_course_service),
                     ingestion: IngestionService = Depends(get_ingestion_service)):
    _owner(courses, teacher, course_id)
    document = ingestion.reindex(document_id)
    if document is None or document.course_id != course_id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Document not found")
    background.add_task(ingestion.index, document_id)
    return _out(document)


@router.delete("/{document_id}", status_code=204)
def delete_document(course_id: int, document_id: int,
                    teacher: User = Depends(current_teacher),
                    courses: CourseService = Depends(get_course_service),
                    ingestion: IngestionService = Depends(get_ingestion_service)):
    _owner(courses, teacher, course_id)
    document = ingestion.documents.get(document_id)
    if document is None or document.course_id != course_id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Document not found")
    ingestion.delete(document_id)
