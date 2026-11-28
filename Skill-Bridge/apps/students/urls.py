from django.urls import path

from . import views

app_name = "students"

urlpatterns = [
    path("profile/", views.profile_view, name="profile"),
    path("profile/delete/<str:model_name>/<int:pk>/", views.delete_item, name="delete_item"),
    path("profile/goals/<int:pk>/delete/", views.goal_delete, name="goal_delete"),
    path("skill-analysis/", views.skill_analysis_view, name="skill_analysis"),
    path("skill-analysis/<int:analysis_id>/", views.skill_analysis_view, name="skill_analysis_detail"),
    path("roadmap/", views.roadmap_view, name="roadmap"),
    path("roadmap/<int:roadmap_id>/", views.roadmap_view, name="roadmap_detail"),
    path("roadmap/task/<int:pk>/toggle/", views.toggle_task, name="toggle_task"),
    path("roadmap/<int:pk>/delete/", views.roadmap_delete, name="roadmap_delete"),
    path("resume/", views.resume_view, name="resume"),
    path("resume/<int:analysis_id>/", views.resume_view, name="resume_detail"),
    path("analytics/", views.analytics_view, name="analytics"),
]
