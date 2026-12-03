from django.urls import path

from .views import attempt_detail, my_attempts, quiz_detail, quiz_list, submit_quiz, topic_mastery, recommendations

urlpatterns = [
    path("quizzes/", quiz_list, name="quiz-list"),
    path("quizzes/<int:pk>/", quiz_detail, name="quiz-detail"),
    path("quizzes/<int:pk>/submit/", submit_quiz, name="quiz-submit"),
    path("attempts/", my_attempts, name="my-attempts"),
    path("attempts/<int:pk>/", attempt_detail, name="attempt-detail"),
    path("topic-mastery/", topic_mastery, name="topic-mastery"),
    path("recommendations/", recommendations, name="recommendations"),
]