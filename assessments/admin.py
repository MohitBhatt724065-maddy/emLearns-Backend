from django.contrib import admin
from django.core.exceptions import ValidationError
from django.forms.models import BaseInlineFormSet

from .models import Answer, Attempt, Choice, Question, Quiz, Topic


@admin.register(Topic)
class TopicAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "course", "lesson_count")
    list_filter = ("course",)
    search_fields = ("name",)
    filter_horizontal = ("lessons",)

    @admin.display(description="Lessons")
    def lesson_count(self, obj):
        return obj.lessons.count()


class ChoiceInlineFormSet(BaseInlineFormSet):
    """Every question must have exactly one correct choice."""

    def clean(self):
        super().clean()
        correct = sum(
            1
            for form in self.forms
            if form.cleaned_data
            and not form.cleaned_data.get("DELETE")
            and form.cleaned_data.get("is_correct")
        )
        if correct != 1:
            raise ValidationError("Mark exactly one choice as correct.")


class ChoiceInline(admin.TabularInline):
    model = Choice
    formset = ChoiceInlineFormSet
    extra = 4
    fields = ("text", "is_correct", "order")


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ("id", "short_text", "quiz", "topic", "order")
    list_filter = ("quiz", "topic")
    search_fields = ("text",)
    list_select_related = ("quiz", "topic")
    inlines = [ChoiceInline]

    @admin.display(description="Question")
    def short_text(self, obj):
        return obj.text[:60]


class QuestionInline(admin.StackedInline):
    model = Question
    extra = 0
    fields = ("order", "topic", "text", "explanation")
    show_change_link = True


@admin.register(Quiz)
class QuizAdmin(admin.ModelAdmin):
    list_display = ("id", "title", "course", "is_published", "time_limit_minutes", "passing_score")
    list_filter = ("course", "is_published")
    search_fields = ("title",)
    inlines = [QuestionInline]


class AnswerInline(admin.TabularInline):
    model = Answer
    extra = 0
    fields = ("question", "choice", "is_correct")
    readonly_fields = fields
    can_delete = False


@admin.register(Attempt)
class AttemptAdmin(admin.ModelAdmin):
    """Read-only: attempts are created by students, never edited by hand."""

    list_display = ("id", "user", "quiz", "score_percent", "passed", "submitted_at")
    list_filter = ("quiz", "passed")
    readonly_fields = (
        "user", "quiz", "score_percent", "correct_count", "total_questions",
        "passed", "time_spent_seconds", "submitted_at",
    )
    inlines = [AnswerInline]

    def has_add_permission(self, request):
        return False
