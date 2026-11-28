from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from apps.accounts.models import Role
from apps.opportunities.models import Job, JobApplication

User = get_user_model()


class OpportunityTests(TestCase):
    def setUp(self):
        self.student_user = User.objects.create_user(
            email="student@example.com", password="StrongPass@123", full_name="Seeker", role=Role.STUDENT
        )
        self.staff = User.objects.create_user(
            email="staff@example.com", password="StrongPass@123", full_name="Officer", role=Role.PLACEMENT
        )
        self.job = Job.objects.create(title="Python Developer", company="Acme", location="Remote", posted_by=self.staff)
        self.api = APIClient()

    def test_student_creates_and_updates_application(self):
        self.api.force_authenticate(self.student_user)
        response = self.api.post("/api/applications/", {"content_type": "job", "object_id": self.job.id}, format="json")
        self.assertEqual(response.status_code, 201, response.data)
        application = JobApplication.objects.get(pk=response.data["id"])
        self.assertEqual(application.status, JobApplication.Status.INTERESTED)
        update = self.api.patch(
            f"/api/applications/{application.id}/", {"status": "applied", "notes": "Tracked internally"}, format="json"
        )
        self.assertEqual(update.status_code, 200)
        application.refresh_from_db()
        self.assertEqual(application.status, "applied")
        self.assertIsNotNone(application.application_date)

    def test_duplicate_application_is_rejected(self):
        self.api.force_authenticate(self.student_user)
        payload = {"content_type": "job", "object_id": self.job.id}
        self.api.post("/api/applications/", payload, format="json")
        second = self.api.post("/api/applications/", payload, format="json")
        self.assertEqual(second.status_code, 400)

    def test_only_staff_can_create_jobs(self):
        self.api.force_authenticate(self.student_user)
        response = self.api.post("/api/jobs/", {"title": "Hack", "company": "X", "location": "Remote"}, format="json")
        self.assertEqual(response.status_code, 403)
        self.api.force_authenticate(self.staff)
        allowed = self.api.post(
            "/api/jobs/", {"title": "Backend Engineer", "company": "Acme", "location": "Remote"}, format="json"
        )
        self.assertEqual(allowed.status_code, 201, allowed.data)

    def test_web_apply_flow_does_not_claim_external_submission(self):
        self.client.force_login(self.student_user)
        response = self.client.post(f"/opportunities/job/{self.job.id}/apply/", {"resume_id": ""})
        self.assertEqual(response.status_code, 302)
        self.assertTrue(
            JobApplication.objects.filter(
                student=self.student_user.student_profile, object_id=self.job.id, status="applied"
            ).exists()
        )
        detail = self.client.get(f"/opportunities/job/{self.job.id}/")
        self.assertContains(detail, "SkillBridge does not submit applications on your behalf")

    def test_role_changed_user_cannot_apply_with_stale_student_profile(self):
        self.student_user.role = Role.MENTOR
        self.student_user.save(update_fields=["role"])
        self.client.force_login(self.student_user)
        response = self.client.post(f"/opportunities/job/{self.job.id}/apply/", {"resume_id": ""})
        self.assertEqual(response.status_code, 302)
        self.assertFalse(JobApplication.objects.exists())

    def test_inactive_opportunity_detail_hidden_from_students(self):
        self.job.is_active = False
        self.job.save(update_fields=["is_active"])
        self.client.force_login(self.student_user)
        self.assertEqual(self.client.get(f"/opportunities/job/{self.job.id}/").status_code, 404)
        self.client.force_login(self.staff)
        self.assertEqual(self.client.get(f"/opportunities/job/{self.job.id}/").status_code, 200)
