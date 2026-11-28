from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APIClient

from apps.accounts.models import Role
from apps.core.models import Skill
from apps.students.models import CareerRoadmap, ResumeAnalysis, RoadmapTask, SkillGapAnalysis, StudentSkill
from apps.students.services import run_gap_analysis, run_roadmap_generation

User = get_user_model()


class StudentBase(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="s@example.com", password="StrongPass@123", full_name="Sample Student", role=Role.STUDENT
        )
        self.student = self.user.student_profile
        self.client = APIClient()
        self.client.force_authenticate(self.user)


class SkillManagementTests(StudentBase):
    def test_create_update_skill_record_via_api(self):
        skill = Skill.objects.create(name="Python", slug="python")
        response = self.client.post(
            "/api/student-skills/",
            {"skill": skill.id, "level": "intermediate", "confidence": 80, "years_experience": 1},
        )
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(StudentSkill.objects.filter(student=self.student).count(), 1)
        detail = reverse("api:student-skill-detail", kwargs={"pk": response.data["id"]})
        update = self.client.patch(detail, {"level": "advanced"}, format="json")
        self.assertEqual(update.status_code, 200)
        self.assertEqual(StudentSkill.objects.get(pk=response.data["id"]).level, "advanced")

    def test_student_cannot_access_another_students_skills(self):
        other = User.objects.create_user(
            email="other@example.com", password="StrongPass@123", full_name="Other Student", role=Role.STUDENT
        )
        skill = Skill.objects.create(name="SQL", slug="sql")
        StudentSkill.objects.create(student=other.student_profile, skill=skill)
        response = self.client.get("/api/student-skills/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 0)


class GapAnalysisTests(StudentBase):
    def test_gap_analysis_uses_recorded_skills_and_labels_engine(self):
        skill = Skill.objects.create(name="Python", slug="python")
        StudentSkill.objects.create(student=self.student, skill=skill, level="intermediate", confidence=80)
        analysis = run_gap_analysis(self.student, "Python Developer", "Web Development")
        self.assertIsInstance(analysis, SkillGapAnalysis)
        self.assertIn(analysis.engine, {"fallback", "gemini"})
        self.assertTrue(analysis.current_skills)
        self.assertTrue(any(item["skill"] == "Python" for item in analysis.current_skills))
        self.assertGreaterEqual(analysis.readiness_score, 0)
        self.assertLessEqual(analysis.readiness_score, 100)

    def test_api_gap_analysis_requires_target_role(self):
        response = self.client.post("/api/ai/skill-gap/", {}, format="json")
        self.assertEqual(response.status_code, 400)
        self.assertFalse(response.data["success"])


class RoadmapTests(StudentBase):
    def test_generated_roadmap_tasks_can_be_completed(self):
        roadmap = run_roadmap_generation(self.student, "Web Development", "Python Developer", "beginner", 2, 3)
        self.assertEqual(CareerRoadmap.objects.count(), 1)
        self.assertGreater(RoadmapTask.objects.filter(roadmap=roadmap).count(), 3)
        task = roadmap.tasks.first()
        self.client.patch(f"/api/roadmap-tasks/{task.id}/", {"is_completed": True}, format="json")
        task.refresh_from_db()
        self.assertTrue(task.is_completed)
        self.assertGreater(roadmap.progress_percent, 0)


class ResumeTests(StudentBase):
    def test_resume_upload_parses_docx_and_scores_sections(self):
        from io import BytesIO

        from docx import Document

        document = Document()
        document.add_heading("Test Student", 0)
        document.add_paragraph("Email: test@example.com")
        document.add_heading("Professional Summary", level=1)
        document.add_paragraph("Python developer with project experience.")
        document.add_heading("Education", level=1)
        document.add_paragraph("B.Tech CSE")
        document.add_heading("Technical Skills", level=1)
        document.add_paragraph("Python, Django, SQL, REST API, Git")
        document.add_heading("Projects", level=1)
        document.add_paragraph("Built a REST API with 100 users and 40% faster queries.")
        document.add_heading("Experience", level=1)
        document.add_paragraph("Intern at Example Corp.")
        document.add_heading("Certifications", level=1)
        document.add_paragraph("Python Fundamentals")
        buffer = BytesIO()
        document.save(buffer)
        upload = SimpleUploadedFile(
            "resume.docx",
            buffer.getvalue(),
            content_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        )
        response = self.client.post(
            "/api/ai/resume/", {"resume": upload, "job_role": "Python Developer"}, format="multipart"
        )
        self.assertEqual(response.status_code, 201, response.data)
        analysis = ResumeAnalysis.objects.get(pk=response.data["id"])
        self.assertGreater(analysis.completeness_score, 0)
        self.assertIn("Python", analysis.detected_skills)

    def test_invalid_file_type_rejected(self):
        upload = SimpleUploadedFile("malware.exe", b"MZ\x00\x00", content_type="application/octet-stream")
        response = self.client.post("/api/ai/resume/", {"resume": upload}, format="multipart")
        self.assertEqual(response.status_code, 400)
        self.assertIn("resume", response.data["errors"])
