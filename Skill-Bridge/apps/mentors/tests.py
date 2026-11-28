from django.contrib.auth import get_user_model
from django.test import TestCase

from apps.accounts.models import Role
from apps.mentors.models import MentorAssignment, MentorFeedback, MentorTask

User = get_user_model()


class MentorTests(TestCase):
    def setUp(self):
        self.mentor_user = User.objects.create_user(
            email="m@example.com", password="StrongPass@123", full_name="Mentor", role=Role.MENTOR
        )
        self.other_mentor = User.objects.create_user(
            email="m2@example.com", password="StrongPass@123", full_name="Other Mentor", role=Role.MENTOR
        )
        self.student_user = User.objects.create_user(
            email="s@example.com", password="StrongPass@123", full_name="Student", role=Role.STUDENT
        )
        MentorAssignment.objects.create(
            mentor=self.mentor_user.mentor_profile, student=self.student_user.student_profile
        )

    def test_assigned_mentor_can_add_feedback_and_task(self):
        self.client.force_login(self.mentor_user)
        url = f"/mentors/students/{self.student_user.student_profile.id}/"
        response = self.client.post(
            url,
            {
                "action": "feedback",
                "rating": 4,
                "strengths": "Good progress",
                "areas_to_improve": "Add metrics",
                "comments": "Keep going",
            },
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(MentorFeedback.objects.filter(student=self.student_user.student_profile).count(), 1)
        task = self.client.post(
            url, {"action": "task", "title": "Practice SQL", "description": "Complete 10 queries", "due_date": ""}
        )
        self.assertEqual(task.status_code, 302)
        self.assertEqual(MentorTask.objects.filter(student=self.student_user.student_profile).count(), 1)

    def test_unassigned_mentor_cannot_view_student(self):
        self.client.force_login(self.other_mentor)
        response = self.client.get(f"/mentors/students/{self.student_user.student_profile.id}/")
        self.assertEqual(response.status_code, 404)

    def test_inactive_assignment_cannot_view_or_mutate_student(self):
        assignment = MentorAssignment.objects.get(
            mentor=self.mentor_user.mentor_profile, student=self.student_user.student_profile
        )
        assignment.status = MentorAssignment.Status.PAUSED
        assignment.save(update_fields=["status"])
        self.client.force_login(self.mentor_user)
        url = f"/mentors/students/{self.student_user.student_profile.id}/"
        self.assertEqual(self.client.get(url).status_code, 404)
        self.assertEqual(
            self.client.post(url, {"action": "feedback", "rating": 5, "comments": "Blocked"}).status_code, 404
        )
        self.assertFalse(MentorFeedback.objects.exists())

    def test_student_sees_tasks_and_feedback(self):
        MentorFeedback.objects.create(
            mentor=self.mentor_user.mentor_profile,
            student=self.student_user.student_profile,
            rating=5,
            comments="Excellent",
        )
        self.client.force_login(self.student_user)
        response = self.client.get("/mentors/my-guidance/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Excellent")
