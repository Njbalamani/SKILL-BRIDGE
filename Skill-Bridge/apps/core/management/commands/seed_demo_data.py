"""Seed a realistic local demonstration dataset from database records only."""

from datetime import timedelta
from io import BytesIO

from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management.base import BaseCommand
from django.utils import timezone
from django.utils.text import slugify

from apps.accounts.models import Role, User
from apps.assessments.models import Assessment, AssessmentAnswer, AssessmentAttempt, Question
from apps.core.models import Course, Enrollment, Notification, Skill
from apps.interviews.models import InterviewQuestion
from apps.mentors.models import MentorAssignment, MentorFeedback, MentoringSession, MentorTask
from apps.opportunities.models import Internship, Job, JobApplication
from apps.placements.models import PlacementEligibility
from apps.students.models import (
    CareerGoal,
    Certification,
    LearningTask,
    Project,
    SkillAssessmentResult,
    StudentSkill,
)
from apps.students.services import run_gap_analysis, run_resume_analysis, run_roadmap_generation

SKILL_NAMES = [
    ("Python", Skill.Category.TECHNICAL),
    ("Django", Skill.Category.TECHNICAL),
    ("REST API", Skill.Category.TECHNICAL),
    ("SQL", Skill.Category.TECHNICAL),
    ("Git", Skill.Category.TECHNICAL),
    ("Testing", Skill.Category.TECHNICAL),
    ("Docker", Skill.Category.TECHNICAL),
    ("Data Structures and Algorithms", Skill.Category.TECHNICAL),
    ("JavaScript", Skill.Category.TECHNICAL),
    ("HTML", Skill.Category.TECHNICAL),
    ("CSS", Skill.Category.TECHNICAL),
    ("React", Skill.Category.TECHNICAL),
    ("Machine Learning", Skill.Category.TECHNICAL),
    ("Linux", Skill.Category.TECHNICAL),
    ("Communication", Skill.Category.SOFT),
    ("Problem Solving", Skill.Category.SOFT),
    ("Teamwork", Skill.Category.SOFT),
    ("UI/UX Design", Skill.Category.DOMAIN),
]

QUESTIONS = {
    "python": [
        (
            "Which keyword is used to define a function in Python?",
            "class",
            "def",
            "lambda",
            "func",
            "B",
            "Python uses the def keyword.",
        ),
        (
            "What does len() return for the list [1, 2, 3]?",
            "2",
            "3",
            "4",
            "Error",
            "B",
            "len() returns the number of elements.",
        ),
        (
            "Which data structure is immutable?",
            "List",
            "Dictionary",
            "Tuple",
            "Set",
            "C",
            "Tuples cannot be changed after creation.",
        ),
        ("What is the output of 3 // 2 in Python?", "1", "1.5", "2", "0", "A", "Floor division returns an integer."),
    ],
    "sql": [
        (
            "Which SQL clause filters rows before grouping?",
            "WHERE",
            "HAVING",
            "ORDER BY",
            "LIMIT",
            "A",
            "WHERE filters rows before GROUP BY.",
        ),
        (
            "Which JOIN returns all rows from the left table?",
            "INNER JOIN",
            "LEFT JOIN",
            "CROSS JOIN",
            "FULL JOIN",
            "B",
            "LEFT JOIN keeps all left rows.",
        ),
        (
            "What does COUNT(*) return?",
            "Distinct values",
            "All rows",
            "Null rows only",
            "Column sum",
            "B",
            "COUNT(*) counts all rows.",
        ),
        (
            "Which statement creates an index?",
            "MAKE INDEX",
            "CREATE INDEX",
            "NEW INDEX",
            "ADD INDEX",
            "B",
            "CREATE INDEX is standard SQL.",
        ),
    ],
    "quantitative": [
        ("If 15% of a number is 45, what is the number?", "200", "300", "250", "450", "B", "45 / 0.15 = 300."),
        (
            "A train travels 120 km in 2 hours. What is its average speed?",
            "50 km/h",
            "60 km/h",
            "70 km/h",
            "80 km/h",
            "B",
            "120 / 2 = 60 km/h.",
        ),
        (
            "What is the compound interest on 1000 at 10% for 2 years?",
            "100",
            "200",
            "210",
            "1210",
            "C",
            "1000*1.1^2 - 1000 = 210.",
        ),
    ],
    "logical": [
        (
            "If all roses are flowers and some flowers fade, which is certain?",
            "All roses fade",
            "Some roses fade",
            "Some flowers fade",
            "No roses fade",
            "C",
            "Only the premise about flowers is certain.",
        ),
        ("Complete the series: 2, 6, 12, 20, ?", "26", "28", "30", "32", "C", "Differences are 4, 6, 8, 10."),
        ("Which word is the odd one out?", "Cube", "Sphere", "Circle", "Pyramid", "C", "Circle is two-dimensional."),
    ],
}


class Command(BaseCommand):
    help = "Create or refresh a realistic local demo dataset (safe to rerun)."

    def handle(self, *args, **options):
        skills = {}
        for name, category in SKILL_NAMES:
            skill, _ = Skill.objects.get_or_create(name=name, defaults={"slug": slugify(name), "category": category})
            skills[name] = skill

        courses = [
            ("Python for Beginners", "SkillBridge Labs", "Programming", "beginner", 20, ["Python"]),
            (
                "Django REST Framework Mastery",
                "SkillBridge Labs",
                "Web Development",
                "intermediate",
                35,
                ["Django", "REST API", "Python"],
            ),
            ("SQL and Database Design", "Data Academy", "Databases", "beginner", 25, ["SQL"]),
            ("Git and Team Workflows", "Dev Tools", "Engineering", "beginner", 8, ["Git"]),
            (
                "Data Structures in Practice",
                "Algo School",
                "Computer Science",
                "intermediate",
                40,
                ["Data Structures and Algorithms"],
            ),
            ("Communication for Developers", "Career Lab", "Soft Skills", "beginner", 6, ["Communication"]),
        ]
        for title, provider, domain, level, hours, names in courses:
            course, _ = Course.objects.get_or_create(
                title=title,
                defaults={"provider": provider, "domain": domain, "level": level, "duration_hours": hours},
            )
            course.skills.set([skills[name] for name in names])

        accounts = [
            ("admin@skillbridge.local", "Avery Admin", Role.ADMIN),
            ("mentor@skillbridge.local", "Maya Mentor", Role.MENTOR),
            ("placement@skillbridge.local", "Priya Placement", Role.PLACEMENT),
            ("student@skillbridge.local", "Sam Student", Role.STUDENT),
            ("ananya@skillbridge.local", "Ananya Rao", Role.STUDENT),
            ("karthik@skillbridge.local", "Karthik Nair", Role.STUDENT),
        ]
        users = {}
        for email, name, role in accounts:
            user, created = User.objects.get_or_create(
                email=email,
                defaults={"full_name": name, "role": role, "department": "Computer Science", "phone": "9876543210"},
            )
            if created:
                user.set_password("Demo@12345")
                user.save()
            users[email] = user

        students = [
            users["student@skillbridge.local"].student_profile,
            users["ananya@skillbridge.local"].student_profile,
            users["karthik@skillbridge.local"].student_profile,
        ]
        profile_data = [
            {
                "cgpa": 8.4,
                "graduation_year": 2027,
                "bio": "Final-year CS student focused on backend engineering.",
                "career_interests": "Python Developer, Backend Engineering",
                "github_url": "https://github.com/example/sam",
            },
            {
                "cgpa": 9.1,
                "graduation_year": 2027,
                "bio": "Data enthusiast building analytics projects.",
                "career_interests": "Data Analyst, Machine Learning",
            },
            {
                "cgpa": 7.8,
                "graduation_year": 2028,
                "bio": "Full-stack learner interested in product engineering.",
                "career_interests": "Full Stack Developer",
            },
        ]
        levels = [
            StudentSkill.Level.INTERMEDIATE,
            StudentSkill.Level.BEGINNER,
            StudentSkill.Level.ADVANCED,
            StudentSkill.Level.BEGINNER,
        ]
        for student, data in zip(students, profile_data, strict=False):
            for key, value in data.items():
                setattr(student, key, value)
            student.save()
            for name, level in zip(
                ["Python", "Django", "SQL", "REST API", "Git", "Communication"], levels, strict=False
            ):
                StudentSkill.objects.get_or_create(
                    student=student,
                    skill=skills[name],
                    defaults={"level": level, "confidence": 70, "years_experience": 1},
                )
            CareerGoal.objects.get_or_create(
                student=student,
                target_role="Python Developer",
                defaults={
                    "domain": "Web Development",
                    "priority": CareerGoal.Priority.HIGH,
                    "notes": "Target campus placements",
                },
            )
            Project.objects.get_or_create(
                student=student,
                title="SkillBridge Portfolio",
                defaults={
                    "description": "Built a REST API with Django and a responsive interface.",
                    "technologies": "Python, Django, PostgreSQL",
                    "is_featured": True,
                },
            )
            Certification.objects.get_or_create(
                student=student, name="Python Fundamentals", defaults={"issuer": "SkillBridge Labs"}
            )
            for title in ["Complete SQL practice set", "Build a REST API project"]:
                LearningTask.objects.get_or_create(
                    student=student, title=title, defaults={"due_date": timezone.localdate() + timedelta(days=7)}
                )
            for index, name in enumerate(["Python", "SQL", "Django"]):
                SkillAssessmentResult.objects.get_or_create(
                    student=student,
                    skill=skills[name],
                    defaults={"score_percent": 72 - index * 9, "taken_at": timezone.now() - timedelta(days=5 + index)},
                )
            Enrollment.objects.get_or_create(
                student=student,
                course=Course.objects.get(title="Python for Beginners"),
                defaults={"status": Enrollment.Status.COMPLETED, "progress_percent": 100},
            )
            Enrollment.objects.get_or_create(
                student=student,
                course=Course.objects.get(title="Django REST Framework Mastery"),
                defaults={"status": Enrollment.Status.IN_PROGRESS, "progress_percent": 45},
            )

        for title, company, kind in [
            ("Python Developer", "Northstar Technologies", "job"),
            ("Backend Engineer", "CloudNine Systems", "job"),
            ("Data Analyst Intern", "Insight Labs", "internship"),
            ("Django Intern", "WebForge Studio", "internship"),
        ]:
            if kind == "job":
                Job.objects.get_or_create(
                    title=title,
                    company=company,
                    defaults={
                        "location": "Chennai",
                        "work_mode": Job.WorkMode.HYBRID,
                        "description": "Work on production Python services.",
                        "requirements": "Python, Django, SQL",
                        "posted_by": users["placement@skillbridge.local"],
                    },
                )
            else:
                Internship.objects.get_or_create(
                    title=title,
                    company=company,
                    defaults={
                        "location": "Remote",
                        "work_mode": Internship.WorkMode.REMOTE,
                        "description": "Guided internship with mentorship.",
                        "requirements": "Python, SQL",
                        "posted_by": users["placement@skillbridge.local"],
                    },
                )

        for job in Job.objects.all():
            job.skills.set([skills["Python"], skills["SQL"]])
        for internship in Internship.objects.all():
            internship.skills.set([skills["Python"], skills["Django"]])

        from django.contrib.contenttypes.models import ContentType

        first_student = students[0]
        job = Job.objects.first()
        application, _ = JobApplication.objects.get_or_create(
            student=first_student,
            content_type=ContentType.objects.get_for_model(Job),
            object_id=job.id,
            defaults={"status": JobApplication.Status.INTERVIEW, "application_date": timezone.localdate()},
        )
        PlacementEligibility.objects.get_or_create(
            student=first_student,
            defaults={
                "is_eligible": True,
                "min_cgpa": 7,
                "min_skill_score": 50,
                "min_assessment_score": 50,
                "reason": "Meets campus placement criteria",
                "reviewed_by": users["placement@skillbridge.local"],
            },
        )

        assessment_config = [
            ("Python Fundamentals", Assessment.Category.PYTHON, 20, 60, "python"),
            ("SQL Basics", Assessment.Category.SQL, 15, 60, "sql"),
            ("Quantitative Aptitude", Assessment.Category.QUANTITATIVE, 20, 50, "quantitative"),
            ("Logical Reasoning", Assessment.Category.LOGICAL, 20, 50, "logical"),
        ]
        for title, category, duration, passing, key in assessment_config:
            assessment, _ = Assessment.objects.get_or_create(
                title=title,
                defaults={
                    "category": category,
                    "duration_minutes": duration,
                    "passing_score": passing,
                    "description": "Campus placement practice assessment.",
                    "created_by": users["admin@skillbridge.local"],
                },
            )
            for index, (text, a, b, c, d, correct, explanation) in enumerate(QUESTIONS[key]):
                Question.objects.get_or_create(
                    assessment=assessment,
                    text=text,
                    defaults={
                        "option_a": a,
                        "option_b": b,
                        "option_c": c,
                        "option_d": d,
                        "correct_choice": correct,
                        "explanation": explanation,
                        "order": index,
                    },
                )

        python_assessment = Assessment.objects.get(title="Python Fundamentals")
        attempt, created_attempt = AssessmentAttempt.objects.get_or_create(
            student=first_student,
            assessment=python_assessment,
            defaults={
                "status": AssessmentAttempt.Status.COMPLETED,
                "started_at": timezone.now() - timedelta(days=2),
                "submitted_at": timezone.now() - timedelta(days=2) + timedelta(minutes=8),
                "deadline": timezone.now() - timedelta(days=2) + timedelta(minutes=20),
            },
        )
        if created_attempt:
            score = 0
            max_score = 0
            for question in python_assessment.questions.all():
                chosen = question.correct_choice if question.order % 3 != 2 else "A"
                answer = AssessmentAnswer.objects.create(
                    attempt=attempt,
                    question=question,
                    selected_choice=chosen,
                    is_correct=chosen == question.correct_choice,
                )
                max_score += question.marks
                score += question.marks if answer.is_correct else 0
            attempt.score = score
            attempt.max_score = max_score
            attempt.status = AssessmentAttempt.Status.COMPLETED
            attempt.save()

        interview_items = [
            (
                "technical",
                "Python",
                "Explain decorators in Python with a practical example.",
                "A decorator wraps a function to add behaviour without changing its source.",
            ),
            (
                "technical",
                "Django",
                "How does the Django ORM protect against SQL injection?",
                "Queries use parameterised SQL generated by the ORM.",
            ),
            ("hr", "", "Tell me about yourself and your career goals.", "Use a concise present-past-future structure."),
            (
                "domain",
                "Web Development",
                "How would you design a REST API for a student portal?",
                "Define resources, status codes, auth and validation.",
            ),
        ]
        for category, domain, question, sample in interview_items:
            InterviewQuestion.objects.get_or_create(
                question=question,
                defaults={
                    "category": category,
                    "domain": domain,
                    "sample_answer": sample,
                    "tips": "Use context, action and result.",
                },
            )

        mentor = users["mentor@skillbridge.local"].mentor_profile
        mentor.expertise.set([skills["Python"], skills["Django"]])
        assignment, _ = MentorAssignment.objects.get_or_create(mentor=mentor, student=first_student)
        MentorTask.objects.get_or_create(
            mentor=mentor,
            student=first_student,
            title="Review Django ORM notes",
            defaults={
                "description": "Summarise three ORM query optimisations.",
                "due_date": timezone.localdate() + timedelta(days=4),
            },
        )
        MentorFeedback.objects.get_or_create(
            mentor=mentor,
            student=first_student,
            rating=4,
            defaults={
                "strengths": "Consistent practice and clear project write-up.",
                "areas_to_improve": "Add more quantified outcomes.",
                "comments": "Good progress this month.",
            },
        )
        MentoringSession.objects.get_or_create(
            mentor=mentor,
            student=first_student,
            scheduled_at=timezone.now() + timedelta(days=3),
            defaults={"duration_minutes": 30, "topic": "Backend interview preparation"},
        )

        Notification.objects.get_or_create(
            user=first_student.user,
            title="Assessment result available",
            defaults={"message": "Your Python Fundamentals result has been recorded.", "kind": "success"},
        )

        run_gap_analysis(first_student, "Python Developer", "Web Development")
        roadmap = run_roadmap_generation(first_student, "Web Development", "Python Developer", "beginner", 2, 4)
        roadmap.tasks.filter(week=1, category="technical").update(is_completed=True)

        docx_bytes = self._sample_docx()
        uploaded = SimpleUploadedFile(
            "demo_resume.docx",
            docx_bytes,
            content_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        )
        if not first_student.resume_analyses.exists():
            run_resume_analysis(
                first_student, uploaded, "Python Developer", "We need Python, Django, SQL and REST API experience."
            )

        self.stdout.write(
            self.style.SUCCESS("SkillBridge demo data ready. Sign in with student@skillbridge.local / Demo@12345")
        )
        self.stdout.write(
            "Other accounts: mentor@skillbridge.local, placement@skillbridge.local, admin@skillbridge.local (same password)."
        )

    @staticmethod
    def _sample_docx():
        from docx import Document

        document = Document()
        document.add_heading("Sam Student", 0)
        document.add_paragraph("Email: sam@example.com | Phone: 9876543210 | LinkedIn: linkedin.com/in/sample")
        document.add_heading("Professional Summary", level=1)
        document.add_paragraph(
            "Final year computer science student focused on Python backend development and REST APIs."
        )
        document.add_heading("Education", level=1)
        document.add_paragraph("B.Tech Computer Science, Example University, 2027. CGPA 8.4/10.")
        document.add_heading("Technical Skills", level=1)
        document.add_paragraph("Python, Django, SQL, REST API, Git, Docker, HTML, CSS, JavaScript, Testing.")
        document.add_heading("Projects", level=1)
        document.add_paragraph(
            "Built a Django REST API for a placement portal; implemented JWT authentication and role-based access; improved query performance by 35%."
        )
        document.add_paragraph("Created a skill gap analyser using Python and Chart.js with 200+ active users.")
        document.add_heading("Experience", level=1)
        document.add_paragraph(
            "Backend intern at Example Labs: developed REST endpoints and wrote unit tests with 80% coverage."
        )
        document.add_heading("Certifications", level=1)
        document.add_paragraph("Python Fundamentals, SkillBridge Labs, 2025.")
        buffer = BytesIO()
        document.save(buffer)
        return buffer.getvalue()
