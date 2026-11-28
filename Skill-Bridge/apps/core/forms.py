from django import forms

from apps.accounts.models import Role
from apps.core.models import Course, PlatformSetting, Skill


class AdminUserCreateForm(forms.ModelForm):
    role = forms.ChoiceField(
        choices=[
            (Role.STUDENT, "Student"),
            (Role.MENTOR, "Mentor"),
            (Role.PLACEMENT, "Placement Officer"),
            (Role.ADMIN, "Administrator"),
        ]
    )
    password = forms.CharField(widget=forms.PasswordInput, min_length=9)

    class Meta:
        from apps.accounts.models import User

        model = User
        fields = ["full_name", "email", "role", "department", "phone"]

    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data["password"])
        if commit:
            user.save()
        return user


class UserRoleForm(forms.ModelForm):
    class Meta:
        from apps.accounts.models import User

        model = User
        fields = ["role", "is_active", "is_staff"]


class SkillForm(forms.ModelForm):
    class Meta:
        model = Skill
        fields = ["name", "slug", "category", "description"]


class CourseForm(forms.ModelForm):
    class Meta:
        model = Course
        fields = [
            "title",
            "provider",
            "domain",
            "description",
            "level",
            "duration_hours",
            "external_url",
            "skills",
            "is_active",
        ]
        widgets = {"description": forms.Textarea(attrs={"rows": 3})}


class PlatformSettingForm(forms.ModelForm):
    class Meta:
        model = PlatformSetting
        fields = ["key", "value", "description"]
        widgets = {"value": forms.Textarea(attrs={"rows": 2}), "description": forms.Textarea(attrs={"rows": 2})}
