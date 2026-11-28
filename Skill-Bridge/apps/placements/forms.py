from django import forms

from .models import PlacementEligibility


class EligibilityForm(forms.ModelForm):
    class Meta:
        model = PlacementEligibility
        fields = ["is_eligible", "min_cgpa", "min_skill_score", "min_assessment_score", "reason"]
        widgets = {"reason": forms.Textarea(attrs={"rows": 3})}
