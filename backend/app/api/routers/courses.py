"""Endpoints for courses and for the teacher's statistics."""
from fastapi import APIRouter, Depends, HTTPException

from app.api.deps import current_teacher, current_user, get_course_service
from app.api.schemas import CourseIn, CourseOut, InteractionOut, StatsOut
from app.application.course_service import CourseService, NotFound, PermissionDenied
from app.domain.entities import Course, User

router = APIRouter(prefix="/api/courses", tags=["courses"])


def to_course_out(c: Course) -> CourseOut:
    return CourseOut(id=c.id, name=c.name, description=c.description, teacher_id=c.teacher_id)


@router.get("", response_model=list[CourseOut])
def list_courses(user: User = Depends(current_user),
                 courses: CourseService = Depends(get_course_service)):
    return [to_course_out(c) for c in courses.list_all()]


@router.post("", response_model=CourseOut, status_code=201)
def create_course(body: CourseIn, teacher: User = Depends(current_teacher),
                  courses: CourseService = Depends(get_course_service)):
    return to_course_out(courses.create(teacher, body.name, body.description))


@router.get("/{course_id}", response_model=CourseOut)
def get_course(course_id: int, user: User = Depends(current_user),
               courses: CourseService = Depends(get_course_service)):
    try:
        return to_course_out(courses.get(course_id))
    except NotFound as e:
        raise HTTPException(404, str(e))


@router.get("/{course_id}/stats", response_model=StatsOut)
def course_stats(course_id: int, teacher: User = Depends(current_teacher),
                 courses: CourseService = Depends(get_course_service)):
    """Statistics of the questions. Only the teacher who owns the course can see them."""
    try:
        st = courses.stats(teacher, course_id)
    except NotFound as e:
        raise HTTPException(404, str(e))
    except PermissionDenied as e:
        raise HTTPException(403, str(e))

    not_useful = [
        InteractionOut(id=i.id, question=i.question, answer=i.answer,
                       answered_from_material=i.answered_from_material,
                       latency_ms=i.latency_ms, useful=i.useful, created_at=i.created_at)
        for i in st.not_useful
    ]
    return StatsOut(questions=st.questions, answered_from_material=st.answered_from_material,
                    refused=st.refused, median_latency_ms=st.median_latency_ms,
                    rated_useful=st.rated_useful, rated_not_useful=st.rated_not_useful,
                    not_useful=not_useful)
