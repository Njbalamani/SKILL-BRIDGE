from django import forms

from .models import Assessment, Question


class AssessmentForm(forms.ModelForm):
    class Meta:
        model = Assessment
        fields = ["title", "category", "description", "duration_minutes", "passing_score", "is_active"]
        widgets = {"description": forms.Textarea(attrs={"rows": 3})}


class QuestionForm(forms.ModelForm):
    class Meta:
        model = Question
        fields = [
            "text",
            "option_a",
            "option_b",
            "option_c",
            "option_d",
            "correct_choice",
            "explanation",
            "marks",
            "difficulty",
            "order",
            "is_active",
        ]
        widgets = {"text": forms.Textarea(attrs={"rows": 3}), "explanation": forms.Textarea(attrs={"rows": 2})}
