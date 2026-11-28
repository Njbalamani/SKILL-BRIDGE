from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework.test import APITestCase

from apps.accounts.models import Role
from apps.assessments.models import Assessment, AssessmentAttempt, Question
from apps.core.models import Skill
from apps.core.services.ai import (
    current_skill_map,
    generate_interview_feedback,
    generate_practice_questions,
    generate_roadmap,
    normalise_role,
    required_level_label,
)
from apps.interviews.models import InterviewQuestion
from apps.mentors.models import MentorAssignment, MentorTask
from apps.students.models import CareerGoal

User = get_user_model()


class ApiPermissionsTests(APITestCase):
    def setUp(self):
        self.student = User.objects.create_user(
            email="student@example.com", password="StrongPass@123", full_name="Student", role=Role.STUDENT
        )
        self.admin = User.objects.create_superuser(
            email="admin@example.com", password="StrongPass@123", full_name="Admin"
        )
        self.mentor = User.objects.create_user(
            email="mentor@example.com", password="StrongPass@123", full_name="Mentor", role=Role.MENTOR
        )
        self.placement = User.objects.create_user(
            email="placement@example.com", password="StrongPass@123", full_name="Placement", role=Role.PLACEMENT
        )

    def test_jwt_token_and_authenticated_request(self):
        response = self.client.post("/api/token/", {"email": "student@example.com", "password": "StrongPass@123"})
        self.assertEqual(response.status_code, 200, response.data)
        token = response.data["access"]
        me = self.client.get("/api/stats/me/", HTTP_AUTHORIZATION=f"Bearer {token}")
        self.assertEqual(me.status_code, 200)
        self.assertTrue(me.data["success"])

    def test_anonymous_api_access_is_denied(self):
        response = self.client.get("/api/student-skills/")
        self.assertEqual(response.status_code, 401)

    def test_admin_only_endpoint_denied_for_students(self):
        self.client.force_authenticate(self.student)
        response = self.client.get("/api/stats/admin/")
        self.assertEqual(response.status_code, 403)
        self.assertIn("success", response.data)
        self.assertFalse(response.data["success"])

    def test_pagination_envelope(self):
        Skill.objects.create(name="Python", slug="python")
        self.client.force_authenticate(self.student)
        response = self.client.get("/api/skills/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["success"], True)
        self.assertIn("results", response.data)
        self.assertIn("count", response.data)

    def test_mentor_cannot_update_skill_verification_via_payload(self):
        skill = Skill.objects.create(name="SQL", slug="sql")
        self.client.force_authenticate(self.student)
        created = self.client.post("/api/student-skills/", {"skill": skill.id, "level": "beginner", "confidence": 50})
        self.assertEqual(created.status_code, 201)
        response = self.client.patch(
            f"/api/student-skills/{created.data['id']}/", {"mentor_verified": True}, format="json"
        )
        self.assertEqual(response.status_code, 403)

    def test_placement_report_csv_export(self):
        self.client.force_authenticate(self.placement)
        response = self.client.get("/api/reports/placement/?export=csv")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "text/csv")

    def test_stats_serialize_database_objects(self):
        CareerGoal.objects.create(student=self.student.student_profile, target_role="Python Developer")
        self.client.force_authenticate(self.student)
        response = self.client.get("/api/stats/me/")
        self.assertEqual(response.status_code, 200, response.data)
        self.assertIsInstance(response.data["data"]["goal"], dict)

    def test_swagger_schema_and_docs_available(self):
        response = self.client.get("/api/schema/")
        self.assertEqual(response.status_code, 200)
        docs = self.client.get("/api/docs/")
        self.assertEqual(docs.status_code, 200)

    def test_students_cannot_read_question_answers(self):
        assessment = Assessment.objects.create(title="Aptitude", category=Assessment.Category.QUANTITATIVE)
        question = Question.objects.create(
            assessment=assessment,
            text="2 + 2 = ?",
            option_a="3",
            option_b="4",
            option_c="5",
            option_d="6",
            correct_choice="B",
        )
        self.client.force_authenticate(self.student)
        self.assertEqual(self.client.get("/api/questions/").status_code, 403)
        self.assertEqual(self.client.get(f"/api/questions/{question.pk}/").status_code, 403)

        self.client.force_authenticate(self.admin)
        response = self.client.get("/api/questions/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["results"][0]["correct_choice"], "B")

    def test_staff_cannot_submit_student_attempt(self):
        assessment = Assessment.objects.create(title="Aptitude", category=Assessment.Category.QUANTITATIVE)
        attempt = AssessmentAttempt.objects.create(
            student=self.student.student_profile,
            assessment=assessment,
            deadline=timezone.now() + timezone.timedelta(minutes=20),
        )
        self.client.force_authenticate(self.admin)
        response = self.client.post(f"/api/attempts/{attempt.pk}/submit/", {"answers": []}, format="json")
        self.assertEqual(response.status_code, 403)
        attempt.refresh_from_db()
        self.assertEqual(attempt.status, AssessmentAttempt.Status.IN_PROGRESS)

    def test_mentor_can_read_but_not_update_student_skill(self):
        skill = Skill.objects.create(name="SQL", slug="sql")
        self.client.force_authenticate(self.student)
        created = self.client.post("/api/student-skills/", {"skill": skill.id, "level": "beginner", "confidence": 50})
        self.assertEqual(created.status_code, 201)

        self.client.force_authenticate(self.mentor)
        detail = self.client.get(f"/api/student-skills/{created.data['id']}/")
        self.assertEqual(detail.status_code, 200)
        updated = self.client.patch(f"/api/student-skills/{created.data['id']}/", {"confidence": 90}, format="json")
        self.assertEqual(updated.status_code, 403)

    def test_ai_fallback_handles_malformed_inputs(self):
        feedback = generate_interview_feedback("Tell me about yourself", None, None)
        self.assertIn("score", feedback)
        self.assertIsInstance(feedback["score"], int)
        questions = generate_practice_questions("technical", count="bad")
        self.assertEqual(len(questions), 3)
        self.assertEqual(normalise_role(123), "123")
        self.assertEqual(required_level_label([]), "intermediate")
        self.assertEqual(current_skill_map(None), {})
        roadmap = generate_roadmap(None, "", "", "", 5, "bad")
        self.assertTrue(roadmap["tasks"])

    def test_role_changed_user_cannot_create_student_api_records(self):
        self.client.force_authenticate(self.student)
        allowed = self.client.post("/api/career-goals/", {"target_role": "Engineer"}, format="json")
        self.assertEqual(allowed.status_code, 201)
        self.student.role = Role.MENTOR
        self.student.save(update_fields=["role"])
        denied = self.client.post("/api/career-goals/", {"target_role": "Another"}, format="json")
        self.assertEqual(denied.status_code, 403)

    def test_interview_question_writes_require_staff(self):
        payload = {"question": "Describe a trade-off you made.", "category": "technical"}
        self.client.force_authenticate(self.student)
        denied = self.client.post("/api/interview-questions/", payload, format="json")
        self.assertEqual(denied.status_code, 403)
        self.client.force_authenticate(self.placement)
        allowed = self.client.post("/api/interview-questions/", payload, format="json")
        self.assertEqual(allowed.status_code, 201, allowed.data)
        self.assertTrue(InterviewQuestion.objects.exists())

    def test_mentor_api_writes_require_active_assignment(self):
        MentorAssignment.objects.create(mentor=self.mentor.mentor_profile, student=self.student.student_profile)
        self.client.force_authenticate(self.mentor)
        created = self.client.post(
            "/api/mentor-tasks/", {"student": self.student.student_profile.id, "title": "Read docs"}, format="json"
        )
        self.assertEqual(created.status_code, 201, created.data)
        task = MentorTask.objects.get(pk=created.data["id"])
        self.assertEqual(task.mentor, self.mentor.mentor_profile)

        other = User.objects.create_user(
            email="other@example.com", password="StrongPass@123", full_name="Other", role=Role.STUDENT
        )
        denied = self.client.post(
            "/api/mentor-tasks/", {"student": other.student_profile.id, "title": "Blocked"}, format="json"
        )
        self.assertEqual(denied.status_code, 403)

        assignment = MentorAssignment.objects.get(
            mentor=self.mentor.mentor_profile, student=self.student.student_profile
        )
        assignment.status = MentorAssignment.Status.PAUSED
        assignment.save(update_fields=["status"])
        denied = self.client.post(
            "/api/mentor-tasks/", {"student": self.student.student_profile.id, "title": "Blocked"}, format="json"
        )
        self.assertEqual(denied.status_code, 403)

    def test_custom_404_page_is_branded(self):
        response = self.client.get("/definitely-not-a-route/")
        self.assertEqual(response.status_code, 404)
        self.assertContains(response, "Page not found", status_code=404)
        self.assertContains(response, "SkillBridge", status_code=404)

    def test_health_endpoint_is_public(self):
        response = self.client.get("/healthz/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok", "service": "skillbridge"})
