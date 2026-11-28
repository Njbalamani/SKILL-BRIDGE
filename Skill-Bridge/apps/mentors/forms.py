from django import forms

from apps.core.models import Skill
from apps.students.models import MentorProfile

from .models import MentorFeedback, MentoringSession, MentorTask


class MentorProfileForm(forms.ModelForm):
    class Meta:
        model = MentorProfile
        fields = ["title", "organisation", "expertise", "years_experience", "bio", "availability", "max_students"]
        widgets = {"bio": forms.Textarea(attrs={"rows": 4})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["expertise"].queryset = Skill.objects.all()


class MentorTaskForm(forms.ModelForm):
    class Meta:
        model = MentorTask
        fields = ["title", "description", "due_date"]
        widgets = {
            "description": forms.Textarea(attrs={"rows": 3}),
            "due_date": forms.DateInput(attrs={"type": "date"}),
        }


class MentorFeedbackForm(forms.ModelForm):
    class Meta:
        model = MentorFeedback
        fields = ["rating", "strengths", "areas_to_improve", "comments"]
        widgets = {
            "strengths": forms.Textarea(attrs={"rows": 2}),
            "areas_to_improve": forms.Textarea(attrs={"rows": 2}),
            "comments": forms.Textarea(attrs={"rows": 3}),
        }


class SessionForm(forms.ModelForm):
    class Meta:
        model = MentoringSession
        fields = ["scheduled_at", "duration_minutes", "topic", "meeting_link"]
        widgets = {"scheduled_at": forms.DateTimeInput(attrs={"type": "datetime-local"})}
