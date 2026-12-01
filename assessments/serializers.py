import random

from rest_framework import serializers

from .models import Attempt, Choice, Question, Quiz


# ---------- Taking a quiz (correct answers are NOT included) ----------

class ChoiceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Choice
        fields = ["id", "text"]


class QuestionSerializer(serializers.ModelSerializer):
    topic = serializers.CharField(source="topic.name")
    choices = serializers.SerializerMethodField()

    class Meta:
        model = Question
        fields = ["id", "text", "topic", "choices"]

    def get_choices(self, obj):
        # Shuffle on every request, so the correct answer is never always
        # in the same position and cannot be memorised between retakes.
        choices = list(obj.choices.all())
        random.shuffle(choices)
        return ChoiceSerializer(choices, many=True).data


class QuizListSerializer(serializers.ModelSerializer):
    course_id = serializers.IntegerField(source="course.id")
    course_title = serializers.CharField(source="course.title")
    question_count = serializers.SerializerMethodField()
    best_score = serializers.SerializerMethodField()
    attempt_count = serializers.SerializerMethodField()

    class Meta:
        model = Quiz
        fields = [
            "id",
            "title",
            "description",
            "course_id",
            "course_title",
            "time_limit_minutes",
            "passing_score",
            "question_count",
            "best_score",
            "attempt_count",
        ]

    def get_question_count(self, obj):
        return obj.questions.count()

    def _attempts(self, obj):
        user = self.context["request"].user
        return obj.attempts.filter(user=user)

    def get_best_score(self, obj):
        best = self._attempts(obj).order_by("-score_percent").first()
        return best.score_percent if best else None

    def get_attempt_count(self, obj):
        return self._attempts(obj).count()


class QuizDetailSerializer(QuizListSerializer):
    questions = QuestionSerializer(many=True)

    class Meta(QuizListSerializer.Meta):
        fields = QuizListSerializer.Meta.fields + ["questions"]


# ---------- Submitting ----------

class SubmitSerializer(serializers.Serializer):
    """Body of POST /quizzes/<id>/submit/.

    answers maps question id -> chosen choice id, e.g. {"12": 45, "13": 50}.
    Questions left out count as unanswered (wrong).
    """

    answers = serializers.DictField(child=serializers.IntegerField(), allow_empty=True)
    time_spent_seconds = serializers.IntegerField(min_value=0, required=False, default=0)


# ---------- Results (only after submitting) ----------

class AttemptSerializer(serializers.ModelSerializer):
    quiz_id = serializers.IntegerField(source="quiz.id")
    quiz_title = serializers.CharField(source="quiz.title")

    class Meta:
        model = Attempt
        fields = [
            "id",
            "quiz_id",
            "quiz_title",
            "score_percent",
            "correct_count",
            "total_questions",
            "passed",
            "time_spent_seconds",
            "submitted_at",
        ]


class AttemptResultSerializer(AttemptSerializer):
    review = serializers.SerializerMethodField()

    class Meta(AttemptSerializer.Meta):
        fields = AttemptSerializer.Meta.fields + ["review"]

    def get_review(self, obj):
        answers = {a.question_id: a for a in obj.answers.all()}
        review = []
        for question in obj.quiz.questions.prefetch_related("choices").select_related("topic"):
            answer = answers.get(question.id)
            correct = next((c for c in question.choices.all() if c.is_correct), None)
            review.append(
                {
                    "question_id": question.id,
                    "question_text": question.text,
                    "topic": question.topic.name,
                    "selected_choice_id": answer.choice_id if answer else None,
                    "correct_choice_id": correct.id if correct else None,
                    "is_correct": answer.is_correct if answer else False,
                    "explanation": question.explanation,
                    "choices": [{"id": c.id, "text": c.text} for c in question.choices.all()],
                }
            )
        return review
