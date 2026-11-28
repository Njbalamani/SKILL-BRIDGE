"""Real-time statistics derived from database records (no hardcoded metrics)."""

from __future__ import annotations

from django.db.models import Avg, Count
from django.utils import timezone

from apps.assessments.models import AssessmentAttempt
from apps.core.models import Enrollment
from apps.opportunities.models import JobApplication
from apps.students.models import LearningTask, ResumeAnalysis, SkillAssessmentResult


def _profile_completion(student) -> int:
    user = student.user
    checks = [
        bool(user.full_name),
        bool(user.phone),
        bool(student.department),
        bool(student.bio),
        bool(student.career_interests),
        bool(student.graduation_year),
        bool(student.linkedin_url or student.github_url),
    ]
    has_projects = student.projects.exists()
    has_certifications = student.certifications.exists()
    has_skills = student.student_skills.exists()
    checks += [has_projects, has_certifications, has_skills]
    return round(sum(checks) * 100 / len(checks))


def student_stats(student) -> dict:
    skills = list(student.student_skills.all())
    skill_score = round(sum(item.score for item in skills) / len(skills)) if skills else 0

    enrollments = Enrollment.objects.filter(student=student)
    completed_courses = enrollments.filter(status=Enrollment.Status.COMPLETED).count()
    in_progress_courses = enrollments.filter(status=Enrollment.Status.IN_PROGRESS).count()

    pending_tasks = LearningTask.objects.filter(student=student).exclude(status=LearningTask.Status.COMPLETED).count()
    latest_analysis = ResumeAnalysis.objects.filter(student=student).order_by("-created_at").first()
    resume_score = latest_analysis.completeness_score if latest_analysis else None

    upcoming_attempts = (
        AssessmentAttempt.objects.filter(
            student=student, status=AssessmentAttempt.Status.IN_PROGRESS, deadline__gte=timezone.now()
        )
        .select_related("assessment")
        .order_by("deadline")
    )

    attempts = AssessmentAttempt.objects.filter(student=student, status=AssessmentAttempt.Status.COMPLETED)
    avg_assessment = attempts.aggregate(value=Avg("percentage"))["value"] or 0

    goal = student.career_goals.order_by("-priority", "-created_at").first()
    gap = student.skill_gap_analyses.order_by("-created_at").first()
    skill_component = gap.readiness_score if gap else skill_score
    profile_component = _profile_completion(student)
    course_component = min(100, completed_courses * 25)
    resume_component = resume_score or 0
    assessment_component = round(float(avg_assessment))
    readiness = round(
        skill_component * 0.30
        + profile_component * 0.15
        + course_component * 0.15
        + resume_component * 0.20
        + assessment_component * 0.20
    )

    applications = JobApplication.objects.filter(student=student)
    return {
        "skill_score": skill_score,
        "skill_count": len(skills),
        "verified_skill_count": student.student_skills.filter(mentor_verified=True).count(),
        "completed_courses": completed_courses,
        "in_progress_courses": in_progress_courses,
        "pending_tasks": pending_tasks,
        "resume_score": resume_score,
        "resume_count": student.resumes.count(),
        "upcoming_assessments": [
            {
                "id": item.id,
                "title": item.assessment.title,
                "deadline": item.deadline,
                "seconds_left": item.time_remaining_seconds,
            }
            for item in upcoming_attempts[:5]
        ],
        "career_readiness": min(100, readiness),
        "profile_completion": profile_component,
        "assessment_average": round(float(avg_assessment), 1),
        "assessment_count": attempts.count(),
        "project_count": student.projects.count(),
        "certification_count": student.certifications.count(),
        "goal": goal,
        "applications_count": applications.count(),
        "applications_by_status": dict(applications.values_list("status").annotate(count=Count("id"))),
        "skill_assessment_count": SkillAssessmentResult.objects.filter(student=student).count(),
        "mentor_feedback_count": student.mentor_feedback.count(),
        "roadmap_progress": (
            active.progress_percent if (active := student.roadmaps.filter(status="active").first()) else 0
        ),
    }


def mentor_stats(mentor) -> dict:
    from apps.mentors.models import MentorFeedback, MentoringSession, MentorTask

    students = mentor.assignments.filter(status="active").select_related("student")
    student_ids = [item.student_id for item in students]
    pending_tasks = MentorTask.objects.filter(mentor=mentor).exclude(status=MentorTask.Status.COMPLETED).count()
    sessions = MentoringSession.objects.filter(mentor=mentor, status="scheduled", scheduled_at__gte=timezone.now())
    avg_rating = MentorFeedback.objects.filter(mentor=mentor).aggregate(value=Avg("rating"))["value"] or 0
    avg_progress = 0
    if student_ids:
        values = [student_stats(item.student)["career_readiness"] for item in students]
        avg_progress = round(sum(values) / len(values))
    return {
        "active_students": len(student_ids),
        "pending_tasks": pending_tasks,
        "upcoming_sessions": sessions.count(),
        "next_sessions": list(sessions[:5]),
        "average_rating": round(float(avg_rating), 1),
        "average_student_readiness": avg_progress,
        "students": students,
        "feedback_count": MentorFeedback.objects.filter(mentor=mentor).count(),
    }


def placement_stats(user) -> dict:
    from apps.placements.models import PlacementEligibility
    from apps.students.models import StudentProfile

    students = StudentProfile.objects.select_related("user")
    total = students.count()
    eligible = PlacementEligibility.objects.filter(is_eligible=True).count()
    applications = JobApplication.objects.all()
    placed = applications.filter(status=JobApplication.Status.SELECTED).count()
    from apps.opportunities.models import Internship, Job

    active_jobs = Job.objects.filter(is_active=True).count()
    active_internships = Internship.objects.filter(is_active=True).count()
    attempts = AssessmentAttempt.objects.filter(status=AssessmentAttempt.Status.COMPLETED)
    by_department = list(students.values("department").annotate(total=Count("id")).order_by("department"))
    by_status = dict(applications.values_list("status").annotate(count=Count("id")))
    by_category = list(
        attempts.values("assessment__category")
        .annotate(total=Count("id"), average=Avg("percentage"))
        .order_by("assessment__category")
    )
    return {
        "total_students": total,
        "eligible_students": eligible,
        "placed_students": placed,
        "placement_rate": round(placed * 100 / total) if total else 0,
        "active_jobs": active_jobs,
        "active_internships": active_internships,
        "total_applications": applications.count(),
        "by_department": by_department,
        "by_status": by_status,
        "by_category": by_category,
        "average_assessment": round(float(attempts.aggregate(value=Avg("percentage"))["value"] or 0), 1),
        "students": students,
    }


def admin_stats() -> dict:
    from django.contrib.auth import get_user_model

    from apps.assessments.models import Assessment, Question
    from apps.core.models import AuditLog, Course, Notification, Skill
    from apps.opportunities.models import Internship, Job
    from apps.students.models import CareerRoadmap, Resume, StudentProfile

    User = get_user_model()
    return {
        "total_users": User.objects.count(),
        "students": User.objects.filter(role="student").count(),
        "mentors": User.objects.filter(role="mentor").count(),
        "placement_officers": User.objects.filter(role="placement").count(),
        "active_users": User.objects.filter(is_active=True).count(),
        "courses": Course.objects.count(),
        "skills": Skill.objects.count(),
        "jobs": Job.objects.count(),
        "internships": Internship.objects.count(),
        "assessments": Assessment.objects.count(),
        "questions": Question.objects.count(),
        "resumes": Resume.objects.count(),
        "roadmaps": CareerRoadmap.objects.count(),
        "notifications": Notification.objects.count(),
        "student_profiles": StudentProfile.objects.count(),
        "audit_logs": AuditLog.objects.count(),
        "role_breakdown": list(User.objects.values("role").annotate(count=Count("id")).order_by("role")),
        "recent_activity": list(AuditLog.objects.select_related("user").order_by("-created_at")[:8]),
        "monthly_signups": _monthly_counts(User.objects.values_list("created_at", flat=True)),
    }


def _monthly_counts(dates) -> list[dict]:
    counts: dict[str, int] = {}
    for value in dates:
        if value and hasattr(value, "strftime"):
            key = value.strftime("%Y-%m")
            counts[key] = counts.get(key, 0) + 1
    return [{"month": key, "count": counts[key]} for key in sorted(counts)[-12:]]
