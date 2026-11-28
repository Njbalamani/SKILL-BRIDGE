"""Account creation hooks that provision role-specific profiles."""

from django.db.models.signals import post_save
from django.dispatch import receiver

from apps.accounts.models import Role, User
from apps.placements.models import PlacementOfficerProfile
from apps.students.models import MentorProfile, StudentProfile


@receiver(post_save, sender=User)
def provision_profile(sender, instance, created, **kwargs):
    if not created:
        return
    if instance.role == Role.STUDENT:
        StudentProfile.objects.get_or_create(
            user=instance,
            defaults={
                "department": instance.department,
                "student_id": f"SB{instance.id:06d}",
            },
        )
    elif instance.role == Role.MENTOR:
        MentorProfile.objects.get_or_create(user=instance, defaults={"title": "Career Mentor"})
    elif instance.role == Role.PLACEMENT:
        PlacementOfficerProfile.objects.get_or_create(user=instance, defaults={"department": instance.department})
