from django.urls import path

from . import views

app_name = "assessments"

urlpatterns = [
    path("", views.assessment_center, name="center"),
    path("start/<int:pk>/", views.start_attempt, name="start"),
    path("attempt/<int:attempt_id>/", views.take_attempt, name="take"),
    path("result/<int:attempt_id>/", views.result, name="result"),
    path("analytics/", views.assessment_analytics, name="analytics"),
    path("manage/", views.manage, name="manage"),
    path("manage/<int:pk>/edit/", views.manage, name="manage_edit"),
    path("manage/<int:assessment_id>/questions/", views.question_manage, name="questions"),
    path("manage/<int:assessment_id>/questions/<int:pk>/edit/", views.question_manage, name="question_edit"),
    path("manage/<int:assessment_id>/questions/<int:pk>/delete/", views.question_delete, name="question_delete"),
]
