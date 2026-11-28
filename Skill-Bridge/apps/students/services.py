"""Application services that persist AI/fallback analysis results."""

from __future__ import annotations

from django.core.files.uploadedfile import UploadedFile
from django.db import transaction

from apps.core.models import Course, Skill
from apps.core.services.ai import generate_gap_analysis, generate_roadmap
from apps.core.services.resume import analyse_resume, extract_text

from .models import (
    CareerRoadmap,
    Resume,
    ResumeAnalysis,
    RoadmapTask,
    SkillGapAnalysis,
)


@transaction.atomic
def run_gap_analysis(student, target_role: str, domain: str = "") -> SkillGapAnalysis:
    result = generate_gap_analysis(student, target_role, domain)
    analysis = SkillGapAnalysis.objects.create(
        student=student,
        target_role=target_role,
        domain=domain,
        current_skills=result["current_skills"],
        missing_skills=result["missing_skills"],
        weak_skills=result["weak_skills"],
        priorities=result["priorities"],
        weekly_plan=result["weekly_plan"],
        recommended_courses=result["recommended_courses"],
        suggestions=result["suggestions"],
        readiness_score=result["readiness_score"],
        skill_coverage_percent=result["skill_coverage_percent"],
        summary=result["summary"],
        engine=result["engine"],
    )
    return analysis


@transaction.atomic
def run_roadmap_generation(
    student, domain: str, target_role: str, experience: str, hours: int, weeks: int, goal=None
) -> CareerRoadmap:
    result = generate_roadmap(student, domain, target_role, experience, hours, weeks, goal)
    roadmap = CareerRoadmap.objects.create(
        student=student,
        goal=goal,
        domain=domain,
        target_role=target_role,
        experience_level=experience,
        hours_per_day=hours,
        duration_weeks=weeks,
        summary=result["summary"],
        engine=result["engine"],
    )
    RoadmapTask.objects.bulk_create(
        [
            RoadmapTask(
                roadmap=roadmap,
                week=item["week"],
                title=item["title"],
                description=item["description"],
                category=item["category"],
            )
            for item in result["tasks"]
        ]
    )
    return roadmap


@transaction.atomic
def run_resume_analysis(
    student, uploaded_file: UploadedFile, job_role: str = "", job_description: str = ""
) -> ResumeAnalysis:
    text = extract_text(uploaded_file)
    resume = Resume.objects.create(
        student=student,
        file=uploaded_file,
        original_name=uploaded_file.name,
    )
    result = analyse_resume(text, job_role, job_description, Skill.objects.all())
    analysis = ResumeAnalysis.objects.create(
        resume=resume,
        student=student,
        job_role=job_role,
        job_description=job_description,
        completeness_score=result["completeness_score"],
        compatibility_score=result["compatibility_score"],
        detected_skills=result["detected_skills"],
        missing_skills=result["missing_skills"],
        missing_sections=result["missing_sections"],
        suggestions=result["suggestions"],
        grammar_issues=result["grammar_issues"],
        summary=result["summary"],
        engine=result["engine"],
    )
    return analysis


def course_suggestions_for_analysis(analysis: SkillGapAnalysis):
    ids = [item.get("id") for item in analysis.recommended_courses if item.get("id")]
    if ids:
        return list(Course.objects.filter(id__in=ids))
    names = [item["skill"] for item in analysis.missing_skills[:5]]
    courses = []
    for name in names:
        courses.extend(Course.objects.filter(is_active=True, skills__name__iexact=name)[:2])
    return list({course.id: course for course in courses}.values())
