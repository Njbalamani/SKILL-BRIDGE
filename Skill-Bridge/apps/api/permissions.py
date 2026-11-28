"""DRF permission classes for role and ownership enforcement."""

from rest_framework.permissions import SAFE_METHODS, BasePermission

from apps.accounts.models import Role


class IsStudent(BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == Role.STUDENT


class IsMentor(BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == Role.MENTOR


class IsPlacementStaff(BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role in {Role.PLACEMENT, Role.ADMIN}


class IsAdmin(BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and (request.user.role == Role.ADMIN or request.user.is_superuser)


class IsOwnerOrStaff(BasePermission):
    """Allow owners full access; mentors and placement/admin staff read-only."""

    def has_object_permission(self, request, view, obj):
        if request.user.is_superuser or request.user.role == Role.ADMIN:
            return True
        owner = getattr(obj, "student", None)
        if owner is None:
            roadmap = getattr(obj, "roadmap", None)
            owner = getattr(roadmap, "student", None)
        if owner is None:
            owner = getattr(obj, "user", None)
        if owner is None:
            return request.method in SAFE_METHODS
        if hasattr(owner, "user"):
            owner = owner.user
        staff_read_only = request.user.role in {Role.MENTOR, Role.PLACEMENT} and request.method in SAFE_METHODS
        return owner == request.user or staff_read_only


class IsSelfOrAdmin(BasePermission):
    def has_object_permission(self, request, view, obj):
        return obj == request.user or request.user.is_superuser or request.user.role == Role.ADMIN
