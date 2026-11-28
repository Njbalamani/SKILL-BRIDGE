"""Forms for the student domain."""

from django import forms

from apps.core.models import Skill

from .models import (
    CareerGoal,
    CareerRoadmap,
    Certification,
    LearningTask,
    Project,
    SkillAssessmentResult,
    StudentProfile,
    StudentSkill,
)


class StudentProfileForm(forms.ModelForm):
    class Meta:
        model = StudentProfile
        fields = [
            "student_id",
            "department",
            "graduation_year",
            "cgpa",
            "bio",
            "city",
            "career_interests",
            "linkedin_url",
            "github_url",
            "status",
        ]
        widgets = {"bio": forms.Textarea(attrs={"rows": 4})}


class StudentSkillForm(forms.ModelForm):
    new_skill = forms.CharField(max_length=100, required=False, help_text="Enter a new skill if not in the list")

    class Meta:
        model = StudentSkill
        fields = ["skill", "level", "confidence", "years_experience", "evidence"]
        widgets = {"evidence": forms.Textarea(attrs={"rows": 2})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["skill"].required = False
        self.fields["skill"].queryset = Skill.objects.all()

    def clean(self):
        cleaned = super().clean()
        if not cleaned.get("skill") and not cleaned.get("new_skill"):
            raise forms.ValidationError("Choose an existing skill or enter a new one.")
        return cleaned

    def save(self, commit=True):
        instance = super().save(commit=False)
        new_name = self.cleaned_data.get("new_skill")
        if new_name and not self.cleaned_data.get("skill"):
            from django.utils.text import slugify

            skill, _ = Skill.objects.get_or_create(
                name__iexact=new_name.strip(),
                defaults={"name": new_name.strip(), "slug": slugify(new_name)[:120]},
            )
            instance.skill = skill
        if commit:
            instance.save()
        return instance


class ProjectForm(forms.ModelForm):
    class Meta:
        model = Project
        fields = ["title", "description", "technologies", "project_url", "start_date", "end_date", "is_featured"]
        widgets = {
            "description": forms.Textarea(attrs={"rows": 3}),
            "start_date": forms.DateInput(attrs={"type": "date"}),
            "end_date": forms.DateInput(attrs={"type": "date"}),
        }


class CertificationForm(forms.ModelForm):
    class Meta:
        model = Certification
        fields = ["name", "issuer", "issue_date", "credential_id", "credential_url"]
        widgets = {"issue_date": forms.DateInput(attrs={"type": "date"})}


class LearningTaskForm(forms.ModelForm):
    class Meta:
        model = LearningTask
        fields = ["title", "description", "due_date", "status", "skill"]
        widgets = {
            "description": forms.Textarea(attrs={"rows": 2}),
            "due_date": forms.DateInput(attrs={"type": "date"}),
        }


class CareerGoalForm(forms.ModelForm):
    class Meta:
        model = CareerGoal
        fields = ["target_role", "domain", "target_company", "target_date", "priority", "notes"]
        widgets = {"target_date": forms.DateInput(attrs={"type": "date"}), "notes": forms.Textarea(attrs={"rows": 2})}


class SkillAssessmentForm(forms.ModelForm):
    class Meta:
        model = SkillAssessmentResult
        fields = ["skill", "score_percent", "notes"]
        widgets = {"notes": forms.Textarea(attrs={"rows": 2})}


class SkillGapForm(forms.Form):
    target_role = forms.CharField(max_length=150, help_text="Example: Python Developer")
    domain = forms.CharField(max_length=120, required=False, help_text="Example: Web Development")


class RoadmapForm(forms.Form):
    domain = forms.CharField(max_length=120, required=False)
    target_role = forms.CharField(max_length=150)
    experience_level = forms.ChoiceField(choices=CareerRoadmap.Experience.choices)
    hours_per_day = forms.IntegerField(min_value=1, max_value=12, initial=2)
    duration_weeks = forms.IntegerField(min_value=1, max_value=52, initial=8)
    goal = forms.ModelChoiceField(queryset=CareerGoal.objects.none(), required=False)

    def __init__(self, student, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["goal"].queryset = CareerGoal.objects.filter(student=student)


class ResumeUploadForm(forms.Form):
    resume = forms.FileField(label="Resume (PDF or DOCX, max 5 MB)")
    job_role = forms.CharField(
        max_length=150, required=False, help_text="Optional target role for compatibility scoring"
    )
    job_description = forms.CharField(
        widget=forms.Textarea(attrs={"rows": 4}), required=False, help_text="Optional pasted job description"
    )

    def clean_resume(self):
        from apps.core.services.resume import ResumeValidationError, validate_resume_upload

        uploaded = self.cleaned_data["resume"]
        try:
            validate_resume_upload(uploaded)
        except ResumeValidationError as exc:
            raise forms.ValidationError(str(exc)) from exc
        return uploaded
