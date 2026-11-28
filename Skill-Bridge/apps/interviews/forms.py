from django import forms


class InterviewPracticeForm(forms.Form):
    prompt = forms.CharField(
        widget=forms.Textarea(attrs={"rows": 2}), required=False, label="Practice question (if not selected from bank)"
    )
    answer_text = forms.CharField(
        widget=forms.Textarea(attrs={"rows": 8, "placeholder": "Type your answer here..."}), min_length=10
    )
    role_context = forms.CharField(max_length=150, required=False, label="Target role (optional)")
    duration_seconds = forms.IntegerField(min_value=0, initial=0, widget=forms.HiddenInput())

    def clean(self):
        cleaned = super().clean()
        if not cleaned.get("prompt") and not self.data.get("question_id"):
            raise forms.ValidationError("Select a question or enter a practice question.")
        return cleaned


class QuestionGenerateForm(forms.Form):
    category = forms.ChoiceField(
        choices=[("technical", "Technical"), ("hr", "HR / Behavioral"), ("domain", "Domain specific")]
    )
    domain = forms.CharField(max_length=120, required=False)
    role = forms.CharField(max_length=150, required=False)
    count = forms.IntegerField(min_value=1, max_value=5, initial=3)


class InterviewFeedbackForm(forms.Form):
    score = forms.IntegerField(min_value=0, max_value=100)
    feedback = forms.CharField(widget=forms.Textarea(attrs={"rows": 4}))
