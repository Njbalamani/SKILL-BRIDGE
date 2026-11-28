from django.test import TestCase
from django.urls import reverse

from apps.accounts.forms import RegistrationForm
from apps.accounts.models import Role, User


class AuthenticationTests(TestCase):
    def test_registration_form_creates_student_and_profile(self):
        form = RegistrationForm(
            data={
                "full_name": "Test Learner",
                "email": "learner@example.com",
                "phone": "1234567890",
                "department": "CSE",
                "role": Role.STUDENT,
                "password1": "StrongPass@123",
                "password2": "StrongPass@123",
                "terms": True,
            }
        )
        self.assertTrue(form.is_valid(), form.errors)
        user = form.save()
        self.assertEqual(user.role, Role.STUDENT)
        self.assertTrue(hasattr(user, "student_profile"))
        self.assertTrue(user.check_password("StrongPass@123"))

    def test_registration_rejects_privileged_role(self):
        form = RegistrationForm(
            data={
                "full_name": "Bad Actor",
                "email": "bad@example.com",
                "role": Role.ADMIN,
                "password1": "StrongPass@123",
                "password2": "StrongPass@123",
                "terms": True,
            }
        )
        self.assertFalse(form.is_valid())
        self.assertIn("role", form.errors)

    def test_login_page_and_flow(self):
        User.objects.create_user(email="signin@example.com", password="StrongPass@123", full_name="Sign In User")
        response = self.client.post(
            reverse("accounts:login"), {"username": "signin@example.com", "password": "StrongPass@123"}
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse("dashboard:home"))

    def test_dashboard_access_requires_login(self):
        response = self.client.get(reverse("dashboard:home"))
        self.assertEqual(response.status_code, 302)
        self.assertIn("/accounts/login/", response.url)
