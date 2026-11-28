"""Forms for jobs, internships and application tracking."""

from django import forms

from .models import Internship, Job, JobApplication


class JobForm(forms.ModelForm):
    class Meta:
        model = Job
        fields = [
            "title",
            "company",
            "location",
            "work_mode",
            "employment_type",
            "salary_min",
            "salary_max",
            "experience_years",
            "description",
            "requirements",
            "skills",
            "deadline",
            "is_active",
        ]
        widgets = {
            "description": forms.Textarea(attrs={"rows": 5}),
            "requirements": forms.Textarea(attrs={"rows": 4}),
            "deadline": forms.DateInput(attrs={"type": "date"}),
        }


class InternshipForm(forms.ModelForm):
    class Meta:
        model = Internship
        fields = [
            "title",
            "company",
            "location",
            "work_mode",
            "stipend",
            "duration_months",
            "is_paid",
            "description",
            "requirements",
            "skills",
            "deadline",
            "is_active",
        ]
        widgets = {
            "description": forms.Textarea(attrs={"rows": 5}),
            "requirements": forms.Textarea(attrs={"rows": 4}),
            "deadline": forms.DateInput(attrs={"type": "date"}),
        }


class ApplicationStatusForm(forms.Form):
    status = forms.ChoiceField(choices=[("", "---------")] + list(JobApplication.Status.choices))
    notes = forms.CharField(widget=forms.Textarea(attrs={"rows": 2}), required=False)
