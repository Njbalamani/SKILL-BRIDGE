from django.urls import path

from . import views

app_name = "placements"

urlpatterns = [
    path("students/", views.student_records, name="students"),
    path("students/<int:student_id>/eligibility/", views.eligibility, name="eligibility"),
    path("applications/", views.applications, name="applications"),
    path("applications/<int:pk>/status/", views.application_status, name="application_status"),
    path("analytics/", views.analytics_view, name="analytics"),
    path("reports/", views.report_view, name="reports"),
    path("reports/export/<str:fmt>/", views.export_report, name="export"),
]
