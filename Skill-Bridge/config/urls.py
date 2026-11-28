"""Root URL configuration."""

from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

from apps.core.views import health_check, landing_page

admin.site.site_header = "SkillBridge Administration"
admin.site.site_title = "SkillBridge Admin"
admin.site.index_title = "Platform administration"

handler403 = "apps.core.views.error_403"
handler404 = "apps.core.views.error_404"
handler500 = "apps.core.views.error_500"

urlpatterns = [
    path("", landing_page, name="landing"),
    path("healthz/", health_check, name="healthz"),
    path("admin/", admin.site.urls),
    path("accounts/", include("apps.accounts.urls")),
    path("dashboard/", include("apps.core.dashboard_urls")),
    path("students/", include("apps.students.urls")),
    path("opportunities/", include("apps.opportunities.urls")),
    path("assessments/", include("apps.assessments.urls")),
    path("interviews/", include("apps.interviews.urls")),
    path("mentors/", include("apps.mentors.urls")),
    path("placements/", include("apps.placements.urls")),
    path("notifications/", include("apps.core.notification_urls")),
    path("settings/", include("apps.core.settings_urls")),
    path("admin-portal/", include("apps.core.admin_urls")),
    path("api/", include("apps.api.urls")),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
