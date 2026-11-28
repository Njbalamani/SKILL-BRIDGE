from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from apps.accounts.models import Role
from apps.placements.models import PlacementEligibility

User = get_user_model()


class PlacementTests(TestCase):
    def setUp(self):
        self.officer = User.objects.create_user(
            email="p@example.com", password="StrongPass@123", full_name="Officer", role=Role.PLACEMENT
        )
        self.student = User.objects.create_user(
            email="s@example.com", password="StrongPass@123", full_name="Student", role=Role.STUDENT
        )
        self.api = APIClient()

    def test_csv_report_contains_real_student_records(self):
        self.client.force_login(self.officer)
        response = self.client.get("/placements/reports/export/csv/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "text/csv")
        self.assertIn(b"Student", response.content)

    def test_pdf_report_is_generated(self):
        self.client.force_login(self.officer)
        response = self.client.get("/placements/reports/export/pdf/")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.content.startswith(b"%PDF"))

    def test_csv_report_escapes_formula_cells(self):
        self.student.full_name = "=SUM(1+1)"
        self.student.save(update_fields=["full_name"])
        self.client.force_login(self.officer)
        response = self.client.get("/placements/reports/export/csv/")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"'=SUM(1+1)", response.content)

    def test_student_cannot_access_placement_dashboard(self):
        self.client.force_login(self.student)
        response = self.client.get("/placements/students/")
        self.assertEqual(response.status_code, 302)
        self.assertIn("/dashboard/", response.url)

    def test_api_eligibility_writes_require_placement_role(self):
        self.api.force_authenticate(self.student)
        response = self.api.post(
            "/api/placement-eligibility/",
            {"student": self.student.student_profile.id, "is_eligible": True},
            format="json",
        )
        self.assertEqual(response.status_code, 403)
        self.api.force_authenticate(self.officer)
        allowed = self.api.post(
            "/api/placement-eligibility/",
            {"student": self.student.student_profile.id, "is_eligible": True},
            format="json",
        )
        self.assertEqual(allowed.status_code, 201, allowed.data)
        self.assertTrue(PlacementEligibility.objects.filter(student=self.student.student_profile).exists())
