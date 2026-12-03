from django.db import transaction
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from .mastery import topic_mastery_for
from .recommendations import recommendations_for
from courses.models import Enrollment

from .models import Answer, Attempt, Choice, Quiz
from .serializers import (
    AttemptResultSerializer,
    AttemptSerializer,
    QuizDetailSerializer,
    QuizListSerializer,
    SubmitSerializer,
)


def _is_enrolled(user, course):
    return Enrollment.objects.filter(user=user, course=course).exists()


def _get_quiz_for_student(request, pk):
    """Return (quiz, None) if the student may take it, else (None, error response)."""
    quiz = get_object_or_404(Quiz, pk=pk, is_published=True, course__is_published=True)
    if not _is_enrolled(request.user, quiz.course):
        return None, Response(
            {"detail": "You must enroll in this course first."},
            status=status.HTTP_403_FORBIDDEN,
        )
    return quiz, None


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def quiz_list(request):
    """Published quizzes from the courses the student is enrolled in."""
    quizzes = (
        Quiz.objects.filter(
            is_published=True,
            course__is_published=True,
            course__enrollments__user=request.user,
        )
        .select_related("course")
        .distinct()
    )
    course_id = request.query_params.get("course")
    if course_id:
        quizzes = quizzes.filter(course_id=course_id)

    serializer = QuizListSerializer(quizzes, many=True, context={"request": request})
    return Response(serializer.data)


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def quiz_detail(request, pk):
    """Questions and choices, without revealing which choice is correct."""
    quiz, error = _get_quiz_for_student(request, pk)
    if error:
        return error
    serializer = QuizDetailSerializer(quiz, context={"request": request})
    return Response(serializer.data)


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def submit_quiz(request, pk):
    """Grade the answers on the server and save the attempt."""
    quiz, error = _get_quiz_for_student(request, pk)
    if error:
        return error

    body = SubmitSerializer(data=request.data)
    body.is_valid(raise_exception=True)
    submitted = body.validated_data["answers"]  # {"question_id": choice_id}

    questions = list(quiz.questions.all())
    if not questions:
        return Response(
            {"detail": "This quiz has no questions yet."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    # Only accept choices that really belong to their question.
    chosen_ids = [cid for cid in submitted.values()]
    choices = {
        c.id: c
        for c in Choice.objects.filter(id__in=chosen_ids, question__quiz=quiz)
    }

    graded = []
    for question in questions:
        choice_id = submitted.get(str(question.id))
        choice = choices.get(choice_id) if choice_id is not None else None
        if choice_id is not None and (choice is None or choice.question_id != question.id):
            return Response(
                {"detail": f"Choice {choice_id} does not belong to question {question.id}."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        graded.append((question, choice, bool(choice and choice.is_correct)))

    correct_count = sum(1 for _, _, ok in graded if ok)
    total = len(questions)
    score = round(correct_count * 100 / total)

    with transaction.atomic():
        attempt = Attempt.objects.create(
            user=request.user,
            quiz=quiz,
            score_percent=score,
            correct_count=correct_count,
            total_questions=total,
            passed=score >= quiz.passing_score,
            time_spent_seconds=body.validated_data["time_spent_seconds"],
        )
        Answer.objects.bulk_create(
            [
                Answer(attempt=attempt, question=q, choice=c, is_correct=ok)
                for q, c, ok in graded
            ]
        )

    return Response(AttemptResultSerializer(attempt).data, status=status.HTTP_201_CREATED)


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def my_attempts(request):
    attempts = Attempt.objects.filter(user=request.user).select_related("quiz")
    quiz_id = request.query_params.get("quiz")
    if quiz_id:
        attempts = attempts.filter(quiz_id=quiz_id)
    return Response(AttemptSerializer(attempts, many=True).data)


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def attempt_detail(request, pk):
    """A past result with its full review. Students only see their own."""
    attempt = get_object_or_404(Attempt, pk=pk, user=request.user)
    return Response(AttemptResultSerializer(attempt).data)



@api_view(["GET"])
@permission_classes([IsAuthenticated])
def topic_mastery(request):
    """The student's accuracy per topic across all quiz attempts, weakest first.

    Optional ?course=<id> limits it to one course.
    """
    course_id = request.query_params.get("course")
    if course_id is not None and not course_id.isdigit():
        return Response({"detail": "course must be a number."}, status=status.HTTP_400_BAD_REQUEST)
    return Response(topic_mastery_for(request.user, int(course_id) if course_id else None))


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def recommendations(request):
    """Up to 3 lessons to study next, based on the student's weakest topics."""
    return Response(recommendations_for(request.user))
