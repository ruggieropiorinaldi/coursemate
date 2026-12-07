from fastapi import APIRouter, Depends, HTTPException, status

from app.api.deps import current_teacher, current_user, get_course_service
from app.api.schemas import CourseIn, CourseOut, InteractionOut, StatsOut
from app.application.course_service import CourseService, NotFound, PermissionDenied
from app.domain.entities import Course, User

router = APIRouter(prefix="/api/courses", tags=["courses"])


def _out(c: Course) -> CourseOut:
    return CourseOut(id=c.id, name=c.name, description=c.description, teacher_id=c.teacher_id)  # type: ignore[arg-type]


@router.get("", response_model=list[CourseOut])
def list_courses(_: User = Depends(current_user), svc: CourseService = Depends(get_course_service)):
    return [_out(c) for c in svc.list_all()]


@router.post("", response_model=CourseOut, status_code=201)
def create_course(body: CourseIn, teacher: User = Depends(current_teacher),
                  svc: CourseService = Depends(get_course_service)):
    return _out(svc.create(teacher, body.name, body.description))


@router.get("/{course_id}", response_model=CourseOut)
def get_course(course_id: int, _: User = Depends(current_user),
               svc: CourseService = Depends(get_course_service)):
    try:
        return _out(svc.get(course_id))
    except NotFound as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(exc)) from exc


@router.get("/{course_id}/stats", response_model=StatsOut)
def course_stats(course_id: int, user: User = Depends(current_teacher),
                 svc: CourseService = Depends(get_course_service)):
    try:
        st = svc.stats(user, course_id)
    except NotFound as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(exc)) from exc
    except PermissionDenied as exc:
        raise HTTPException(status.HTTP_403_FORBIDDEN, str(exc)) from exc
    return StatsOut(
        questions=st.questions, answered_from_material=st.answered_from_material,
        refused=st.refused, median_latency_ms=st.median_latency_ms,
        rated_useful=st.rated_useful, rated_not_useful=st.rated_not_useful,
        not_useful=[InteractionOut(id=i.id, question=i.question, answer=i.answer,  # type: ignore[arg-type]
                                   answered_from_material=i.answered_from_material,
                                   latency_ms=i.latency_ms, useful=i.useful,
                                   created_at=i.created_at) for i in st.not_useful],
    )
