"""Use cases for courses, feedback and teacher statistics."""
from __future__ import annotations

from dataclasses import dataclass
from statistics import median

from app.domain.entities import Course, Interaction, Role, User
from app.domain.ports import CourseRepository, InteractionRepository


class PermissionDenied(Exception):
    pass


class NotFound(Exception):
    pass


@dataclass
class CourseStats:
    questions: int
    answered_from_material: int
    refused: int
    median_latency_ms: int
    rated_useful: int
    rated_not_useful: int
    not_useful: list[Interaction]


class CourseService:
    def __init__(self, courses: CourseRepository, interactions: InteractionRepository) -> None:
        self.courses = courses
        self.interactions = interactions

    def create(self, teacher: User, name: str, description: str) -> Course:
        if teacher.role != Role.TEACHER:
            raise PermissionDenied("Only teachers can create courses")
        return self.courses.add(
            Course(id=None, name=name.strip(), description=description.strip(), teacher_id=teacher.id)  # type: ignore[arg-type]
        )

    def list_all(self) -> list[Course]:
        return self.courses.list_all()

    def get(self, course_id: int) -> Course:
        course = self.courses.get(course_id)
        if course is None:
            raise NotFound("Course not found")
        return course

    def check_owner(self, user: User, course_id: int) -> Course:
        """Only the teacher who owns the course can change it."""
        course = self.get(course_id)
        if user.role != Role.TEACHER or course.teacher_id != user.id:
            raise PermissionDenied("Only the teacher of this course can do this")
        return course

    def give_feedback(self, user: User, interaction_id: int, useful: bool) -> None:
        interaction = self.interactions.get(interaction_id)
        if interaction is None:
            raise NotFound("Answer not found")
        if interaction.user_id != user.id:
            raise PermissionDenied("You can rate only your own answers")
        self.interactions.set_feedback(interaction_id, useful)

    def stats(self, user: User, course_id: int) -> CourseStats:
        self.check_owner(user, course_id)
        items = self.interactions.list_by_course(course_id)
        latencies = [i.latency_ms for i in items]
        return CourseStats(
            questions=len(items),
            answered_from_material=sum(i.answered_from_material for i in items),
            refused=sum(not i.answered_from_material for i in items),
            median_latency_ms=int(median(latencies)) if latencies else 0,
            rated_useful=sum(i.useful is True for i in items),
            rated_not_useful=sum(i.useful is False for i in items),
            not_useful=[i for i in items if i.useful is False],
        )
