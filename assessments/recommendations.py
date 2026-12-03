"""What a student should study next.

Rule-based baseline: start from the student's weakest topics (see mastery.py)
and point to the lessons that teach them. Every recommendation carries a
plain-language reason, so students can see why it was suggested.

Later, an ML model can rank topics differently; this module is the baseline
it has to beat.
"""

from courses.models import Enrollment, LessonProgress

from .mastery import topic_mastery_for
from .models import Topic

# Only topics the student is struggling with produce recommendations.
WEAK_STATUSES = {"needs_work", "developing"}
MAX_RECOMMENDATIONS = 3


def _ordered_published_lessons(topic):
    return (
        topic.lessons.filter(is_published=True, module__course__is_published=True)
        .select_related("module", "module__course")
        .order_by("module__course_id", "module__order", "order", "id")
    )


def recommendations_for(user, limit=MAX_RECOMMENDATIONS):
    weak_topics = [row for row in topic_mastery_for(user) if row["status"] in WEAK_STATUSES]
    if not weak_topics:
        return []

    topics = Topic.objects.in_bulk([row["topic_id"] for row in weak_topics])
    completed_ids = set(
        LessonProgress.objects.filter(user=user, completed=True).values_list("lesson_id", flat=True)
    )
    enrolled_course_ids = set(Enrollment.objects.filter(user=user).values_list("course_id", flat=True))

    results = []
    recommended_lesson_ids = set()

    for row in weak_topics:  # already weakest first
        topic = topics.get(row["topic_id"])
        if topic is None:
            continue
        lessons = [l for l in _ordered_published_lessons(topic) if l.id not in recommended_lesson_ids]
        if not lessons:
            continue  # nothing linked to this topic yet

        unfinished = [l for l in lessons if l.id not in completed_ids]
        lesson = unfinished[0] if unfinished else lessons[0]
        is_review = not unfinished

        score = f"{row['correct']} of {row['total']} correct ({row['accuracy']}%)"
        if is_review:
            reason = f"You finished this lesson, but scored {score} on {row['topic']}. Review it."
        else:
            reason = f"You scored {score} on {row['topic']}. This lesson covers it."

        course = lesson.module.course
        results.append(
            {
                "topic_id": topic.id,
                "topic": row["topic"],
                "accuracy": row["accuracy"],
                "status": row["status"],
                "lesson_id": lesson.id,
                "lesson_title": lesson.title,
                "module_title": lesson.module.title,
                "course_id": course.id,
                "course_title": course.title,
                "is_enrolled": course.id in enrolled_course_ids,
                "is_review": is_review,
                "reason": reason,
            }
        )
        recommended_lesson_ids.add(lesson.id)
        if len(results) >= limit:
            break

    return results
