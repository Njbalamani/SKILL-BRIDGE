from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import Role
from apps.assessments.models import Assessment, AssessmentAttempt, Question

User = get_user_model()


class AssessmentTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="test@example.com", password="StrongPass@123", full_name="Quiz Student", role=Role.STUDENT
        )
        self.api = APIClient()
        self.api.force_authenticate(self.user)
        self.assessment = Assessment.objects.create(
            title="Python Basics", category="python", duration_minutes=10, passing_score=50
        )
        self.q1 = Question.objects.create(
            assessment=self.assessment,
            text="2+2?",
            option_a="3",
            option_b="4",
            option_c="5",
            option_d="6",
            correct_choice="B",
        )
        self.q2 = Question.objects.create(
            assessment=self.assessment,
            text="3+3?",
            option_a="4",
            option_b="5",
            option_c="6",
            option_d="7",
            correct_choice="C",
        )

    def test_submit_evaluates_answers_and_marks_passed(self):
        start = self.api.post(f"/api/assessments/{self.assessment.id}/start/", {}, format="json")
        self.assertEqual(start.status_code, 201, start.data)
        attempt_id = start.data["id"]
        submit = self.api.post(
            f"/api/attempts/{attempt_id}/submit/",
            {
                "answers": [
                    {"question": self.q1.id, "selected_choice": "B"},
                    {"question": self.q2.id, "selected_choice": "A"},
                ]
            },
            format="json",
        )
        self.assertEqual(submit.status_code, 200, submit.data)
        attempt = AssessmentAttempt.objects.get(pk=attempt_id)
        self.assertEqual(attempt.score, 1)
        self.assertEqual(attempt.max_score, 2)
        self.assertEqual(float(attempt.percentage), 50.0)
        self.assertTrue(attempt.passed)

    def test_wrong_choices_are_recorded_for_review(self):
        attempt = AssessmentAttempt.objects.create(student=self.user.student_profile, assessment=self.assessment)
        self.api.post(
            f"/api/attempts/{attempt.id}/submit/",
            {
                "answers": [
                    {"question": self.q1.id, "selected_choice": "A", "marked_for_review": True},
                    {"question": self.q2.id, "selected_choice": "C"},
                ]
            },
            format="json",
        )
        answer = attempt.answers.get(question=self.q1)
        self.assertFalse(answer.is_correct)
        self.assertTrue(answer.marked_for_review)
        self.assertTrue(attempt.answers.get(question=self.q2).is_correct)

    def test_expired_attempt_cannot_be_submitted(self):
        attempt = AssessmentAttempt.objects.create(student=self.user.student_profile, assessment=self.assessment)
        attempt.deadline = timezone.now() - timedelta(minutes=1)
        attempt.save()
        response = self.api.post(f"/api/attempts/{attempt.id}/submit/", {"answers": []}, format="json")
        self.assertEqual(response.status_code, 400)
        attempt.refresh_from_db()
        self.assertEqual(attempt.status, "expired")

    def test_web_assessment_center_lists_active_assessments(self):
        self.client.force_login(self.user)
        response = self.client.get("/assessments/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Python Basics")
