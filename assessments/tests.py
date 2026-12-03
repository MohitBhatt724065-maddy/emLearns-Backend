from django.contrib.auth.models import User
from rest_framework import status
from rest_framework.test import APITestCase

from courses.models import Course, Enrollment

from .models import Answer, Attempt, Choice, Question, Quiz, Topic


class QuizTestData(APITestCase):
    """One published course with a published 2-question quiz (pass mark 50%),
    a draft quiz, and an enrolled student."""

    def setUp(self):
        self.course = Course.objects.create(
            title="Neuroscience Foundations", description="Basics", is_published=True
        )
        self.topic_nerves = Topic.objects.create(course=self.course, name="Cranial nerves")
        self.topic_brainstem = Topic.objects.create(course=self.course, name="Brainstem")

        self.quiz = Quiz.objects.create(
            course=self.course, title="Cranial Nerves Quiz", passing_score=50, is_published=True
        )
        self.draft_quiz = Quiz.objects.create(
            course=self.course, title="Draft Quiz", is_published=False
        )

        self.q1 = Question.objects.create(
            quiz=self.quiz, topic=self.topic_nerves, order=1,
            text="Which cranial nerve controls lateral eye movement?",
            explanation="CN VI (abducens) innervates the lateral rectus.",
        )
        self.q1_right = Choice.objects.create(question=self.q1, text="Abducens (VI)", is_correct=True)
        self.q1_wrong = Choice.objects.create(question=self.q1, text="Trochlear (IV)")

        self.q2 = Question.objects.create(
            quiz=self.quiz, topic=self.topic_brainstem, order=2,
            text="Where is the nucleus of CN VI?",
            explanation="The abducens nucleus lies in the pons.",
        )
        self.q2_right = Choice.objects.create(question=self.q2, text="Pons", is_correct=True)
        self.q2_wrong = Choice.objects.create(question=self.q2, text="Midbrain")

        self.student = User.objects.create_user("maya", "maya@example.com", "Neuro!2026pass")
        Enrollment.objects.create(user=self.student, course=self.course)
        self.client.force_authenticate(user=self.student)

    def submit(self, answers, time_spent=90, quiz=None):
        quiz = quiz or self.quiz
        return self.client.post(
            f"/api/quizzes/{quiz.id}/submit/",
            {"answers": {str(q): c for q, c in answers.items()}, "time_spent_seconds": time_spent},
            format="json",
        )


class QuizAccessTests(QuizTestData):

    def test_quiz_list_requires_login(self):
        self.client.force_authenticate(user=None)
        response = self.client.get("/api/quizzes/")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_quiz_list_shows_only_published_quizzes_of_enrolled_courses(self):
        other_course = Course.objects.create(title="Other", description="x", is_published=True)
        Quiz.objects.create(course=other_course, title="Not enrolled quiz", is_published=True)

        response = self.client.get("/api/quizzes/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual([q["title"] for q in response.data], ["Cranial Nerves Quiz"])
        self.assertEqual(response.data[0]["question_count"], 2)
        self.assertIsNone(response.data[0]["best_score"])

    def test_quiz_detail_never_reveals_correct_answers(self):
        response = self.client.get(f"/api/quizzes/{self.quiz.id}/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        body = str(response.data)
        self.assertNotIn("is_correct", body)
        self.assertNotIn("explanation", body)
        self.assertEqual(response.data["questions"][0]["topic"], "Cranial nerves")
        self.assertEqual(len(response.data["questions"][0]["choices"]), 2)

    def test_choices_are_shuffled_between_requests(self):
        for i in range(3, 9):
            Choice.objects.create(question=self.q1, text=f"Distractor {i}", order=i)

        orders = {
            tuple(c["id"] for c in self.client.get(f"/api/quizzes/{self.quiz.id}/").data["questions"][0]["choices"])
            for _ in range(10)
        }

        # 8 choices give 40,320 possible orders; 10 identical results would mean no shuffling
        self.assertGreater(len(orders), 1)
        self.assertEqual({len(o) for o in orders}, {8})

    def test_draft_quiz_returns_404(self):
        response = self.client.get(f"/api/quizzes/{self.draft_quiz.id}/")
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_not_enrolled_student_cannot_open_or_submit(self):
        outsider = User.objects.create_user("ravi", "ravi@example.com", "Neuro!2026pass")
        self.client.force_authenticate(user=outsider)

        detail = self.client.get(f"/api/quizzes/{self.quiz.id}/")
        submit = self.submit({self.q1.id: self.q1_right.id})

        self.assertEqual(detail.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(submit.status_code, status.HTTP_403_FORBIDDEN)
        self.assertFalse(Attempt.objects.exists())


class QuizGradingTests(QuizTestData):

    def test_all_correct_scores_100_and_passes(self):
        response = self.submit({self.q1.id: self.q1_right.id, self.q2.id: self.q2_right.id})

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["score_percent"], 100)
        self.assertEqual(response.data["correct_count"], 2)
        self.assertTrue(response.data["passed"])

    def test_one_wrong_scores_50_and_passes_at_50_percent_mark(self):
        response = self.submit({self.q1.id: self.q1_right.id, self.q2.id: self.q2_wrong.id})

        self.assertEqual(response.data["score_percent"], 50)
        self.assertTrue(response.data["passed"])

    def test_unanswered_question_counts_as_wrong(self):
        response = self.submit({self.q1.id: self.q1_wrong.id})

        self.assertEqual(response.data["score_percent"], 0)
        self.assertFalse(response.data["passed"])
        unanswered = response.data["review"][1]
        self.assertIsNone(unanswered["selected_choice_id"])
        self.assertFalse(unanswered["is_correct"])

    def test_result_review_shows_correct_answer_explanation_and_topic(self):
        response = self.submit({self.q1.id: self.q1_wrong.id, self.q2.id: self.q2_right.id})

        first = response.data["review"][0]
        self.assertEqual(first["selected_choice_id"], self.q1_wrong.id)
        self.assertEqual(first["correct_choice_id"], self.q1_right.id)
        self.assertEqual(first["topic"], "Cranial nerves")
        self.assertIn("lateral rectus", first["explanation"])

    def test_every_answer_is_saved_for_later_analysis(self):
        self.submit({self.q1.id: self.q1_right.id, self.q2.id: self.q2_wrong.id}, time_spent=75)

        attempt = Attempt.objects.get()
        self.assertEqual(attempt.time_spent_seconds, 75)
        saved = {a.question_id: a.is_correct for a in Answer.objects.filter(attempt=attempt)}
        self.assertEqual(saved, {self.q1.id: True, self.q2.id: False})

    def test_choice_from_another_question_is_rejected(self):
        response = self.submit({self.q1.id: self.q2_right.id})

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(Attempt.objects.exists())

    def test_best_score_is_shown_after_attempts(self):
        self.submit({self.q1.id: self.q1_wrong.id})
        self.submit({self.q1.id: self.q1_right.id, self.q2.id: self.q2_right.id})

        response = self.client.get("/api/quizzes/")

        self.assertEqual(response.data[0]["best_score"], 100)
        self.assertEqual(response.data[0]["attempt_count"], 2)


class AttemptHistoryTests(QuizTestData):

    def test_students_only_see_their_own_attempts(self):
        self.submit({self.q1.id: self.q1_right.id})
        other = User.objects.create_user("ravi", "ravi@example.com", "Neuro!2026pass")
        Enrollment.objects.create(user=other, course=self.course)
        self.client.force_authenticate(user=other)

        list_response = self.client.get("/api/attempts/")
        detail_response = self.client.get(f"/api/attempts/{Attempt.objects.get().id}/")

        self.assertEqual(list_response.data, [])
        self.assertEqual(detail_response.status_code, status.HTTP_404_NOT_FOUND)



class TopicMasteryTests(QuizTestData):
    """GET /api/topic-mastery/ : accuracy per topic across all attempts."""

    def three_attempts(self):
        # Cranial nerves (q1): right, right, wrong  -> 2/3 = 67%
        # Brainstem (q2):      wrong, right, wrong  -> 1/3 = 33%
        self.submit({self.q1.id: self.q1_right.id, self.q2.id: self.q2_wrong.id})
        self.submit({self.q1.id: self.q1_right.id, self.q2.id: self.q2_right.id})
        self.submit({self.q1.id: self.q1_wrong.id, self.q2.id: self.q2_wrong.id})

    def test_requires_login(self):
        self.client.force_authenticate(user=None)
        response = self.client.get("/api/topic-mastery/")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_empty_before_any_attempt(self):
        response = self.client.get("/api/topic-mastery/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data, [])

    def test_accuracy_per_topic_across_attempts_weakest_first(self):
        self.three_attempts()

        response = self.client.get("/api/topic-mastery/")

        self.assertEqual([r["topic"] for r in response.data], ["Brainstem", "Cranial nerves"])
        brainstem, nerves = response.data
        self.assertEqual((brainstem["correct"], brainstem["total"], brainstem["accuracy"]), (1, 3, 33))
        self.assertEqual(brainstem["status"], "needs_work")
        self.assertEqual((nerves["correct"], nerves["total"], nerves["accuracy"]), (2, 3, 67))
        self.assertEqual(nerves["status"], "developing")
        self.assertEqual(nerves["course_title"], "Neuroscience Foundations")

    def test_too_few_answers_is_marked_not_enough_data(self):
        self.submit({self.q1.id: self.q1_right.id, self.q2.id: self.q2_right.id})

        response = self.client.get("/api/topic-mastery/")

        self.assertTrue(all(r["status"] == "not_enough_data" for r in response.data))

    def test_students_only_see_their_own_mastery(self):
        self.three_attempts()
        other = User.objects.create_user("ravi", "ravi@example.com", "Neuro!2026pass")
        self.client.force_authenticate(user=other)

        response = self.client.get("/api/topic-mastery/")

        self.assertEqual(response.data, [])

    def test_course_filter(self):
        self.three_attempts()
        other_course = Course.objects.create(title="Other", description="x", is_published=True)

        same = self.client.get(f"/api/topic-mastery/?course={self.course.id}")
        other = self.client.get(f"/api/topic-mastery/?course={other_course.id}")
        bad = self.client.get("/api/topic-mastery/?course=abc")

        self.assertEqual(len(same.data), 2)
        self.assertEqual(other.data, [])
        self.assertEqual(bad.status_code, status.HTTP_400_BAD_REQUEST)


class MasteryStatusTests(APITestCase):
    """The thresholds behind each status label."""

    def test_thresholds(self):
        from .mastery import mastery_status

        self.assertEqual(mastery_status(2, 2), "not_enough_data")
        self.assertEqual(mastery_status(4, 5), "strong")        # 80%
        self.assertEqual(mastery_status(3, 4), "developing")    # 75%
        self.assertEqual(mastery_status(2, 4), "developing")    # 50%
        self.assertEqual(mastery_status(1, 3), "needs_work")    # 33%

class RecommendationTests(QuizTestData):
    """GET /api/recommendations/ : lessons for the weakest topics."""

    def setUp(self):
        super().setUp()
        from courses.models import Lesson, Module

        module = Module.objects.create(course=self.course, title="Revision", order=1)
        self.nerves_lesson_1 = Lesson.objects.create(module=module, title="Nerves part 1", order=1, is_published=True)
        self.nerves_lesson_2 = Lesson.objects.create(module=module, title="Nerves part 2", order=2, is_published=True)
        self.brainstem_lesson = Lesson.objects.create(module=module, title="Brainstem", order=3, is_published=True)
        self.topic_nerves.lessons.add(self.nerves_lesson_1, self.nerves_lesson_2)
        self.topic_brainstem.lessons.add(self.brainstem_lesson)

    def weak_in_both(self):
        # Brainstem 1/3 (needs work), cranial nerves 2/3 (developing)
        self.submit({self.q1.id: self.q1_right.id, self.q2.id: self.q2_wrong.id})
        self.submit({self.q1.id: self.q1_right.id, self.q2.id: self.q2_right.id})
        self.submit({self.q1.id: self.q1_wrong.id, self.q2.id: self.q2_wrong.id})

    def complete(self, lesson):
        from courses.models import LessonProgress

        LessonProgress.objects.create(user=self.student, lesson=lesson, completed=True)

    def test_requires_login(self):
        self.client.force_authenticate(user=None)
        response = self.client.get("/api/recommendations/")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_nothing_before_any_quiz(self):
        response = self.client.get("/api/recommendations/")
        self.assertEqual(response.data, [])

    def test_weakest_topic_first_with_a_reason(self):
        self.weak_in_both()

        response = self.client.get("/api/recommendations/")

        self.assertEqual([r["lesson_title"] for r in response.data], ["Brainstem", "Nerves part 1"])
        first = response.data[0]
        self.assertEqual(first["topic"], "Brainstem")
        self.assertIn("1 of 3 correct (33%)", first["reason"])
        self.assertFalse(first["is_review"])
        self.assertTrue(first["is_enrolled"])

    def test_skips_lessons_already_completed(self):
        self.weak_in_both()
        self.complete(self.nerves_lesson_1)

        response = self.client.get("/api/recommendations/")

        self.assertIn("Nerves part 2", [r["lesson_title"] for r in response.data])
        self.assertNotIn("Nerves part 1", [r["lesson_title"] for r in response.data])

    def test_suggests_review_when_all_lessons_done_but_still_weak(self):
        self.weak_in_both()
        self.complete(self.brainstem_lesson)

        brainstem = self.client.get("/api/recommendations/").data[0]

        self.assertEqual(brainstem["lesson_title"], "Brainstem")
        self.assertTrue(brainstem["is_review"])
        self.assertIn("Review it", brainstem["reason"])

    def test_strong_topics_get_no_recommendations(self):
        for _ in range(3):
            self.submit({self.q1.id: self.q1_right.id, self.q2.id: self.q2_right.id})

        self.assertEqual(self.client.get("/api/recommendations/").data, [])

    def test_unpublished_lessons_are_never_recommended(self):
        self.weak_in_both()
        self.brainstem_lesson.is_published = False
        self.brainstem_lesson.save()

        titles = [r["lesson_title"] for r in self.client.get("/api/recommendations/").data]

        self.assertNotIn("Brainstem", titles)
        self.assertEqual(titles, ["Nerves part 1"])

    def test_students_only_get_their_own_recommendations(self):
        self.weak_in_both()
        other = User.objects.create_user("ravi", "ravi@example.com", "Neuro!2026pass")
        self.client.force_authenticate(user=other)

        self.assertEqual(self.client.get("/api/recommendations/").data, [])
