"""How well a student knows each topic.

This is the rule-based baseline: accuracy over every answer the student has
given on a topic. It lives in its own module so a better model (for example
Bayesian Knowledge Tracing) can replace `topic_mastery_for` later without
changing the API view or the frontend.
"""

from django.db.models import Count, Max, Q

from .models import Answer

# Fewer answers than this and a percentage says little about the student.
MIN_ANSWERS = 3

STRONG_AT = 80      # accuracy % at or above which a topic counts as strong
DEVELOPING_AT = 50  # accuracy % at or above which a topic counts as developing


def mastery_status(correct, total):
    if total < MIN_ANSWERS:
        return "not_enough_data"
    accuracy = correct * 100 / total
    if accuracy >= STRONG_AT:
        return "strong"
    if accuracy >= DEVELOPING_AT:
        return "developing"
    return "needs_work"


def topic_mastery_for(user, course_id=None):
    """One row per topic the user has answered, weakest first."""
    answers = Answer.objects.filter(attempt__user=user)
    if course_id is not None:
        answers = answers.filter(question__topic__course_id=course_id)

    rows = (
        answers.values(
            "question__topic_id",
            "question__topic__name",
            "question__topic__course_id",
            "question__topic__course__title",
        )
        .annotate(
            total=Count("id"),
            correct=Count("id", filter=Q(is_correct=True)),
            last_answered=Max("attempt__submitted_at"),
        )
    )

    result = []
    for row in rows:
        total, correct = row["total"], row["correct"]
        result.append(
            {
                "topic_id": row["question__topic_id"],
                "topic": row["question__topic__name"],
                "course_id": row["question__topic__course_id"],
                "course_title": row["question__topic__course__title"],
                "correct": correct,
                "total": total,
                "accuracy": round(correct * 100 / total),
                "status": mastery_status(correct, total),
                "last_answered": row["last_answered"],
            }
        )

    # Weakest first; topics without enough data go last.
    result.sort(key=lambda r: (r["status"] == "not_enough_data", r["accuracy"], -r["total"]))
    return result