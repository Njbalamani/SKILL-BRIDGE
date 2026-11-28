from django.urls import path

from . import views

app_name = "mentors"

urlpatterns = [
    path("", views.students, name="students"),
    path("profile/", views.mentor_profile, name="profile"),
    path("students/<int:pk>/", views.student_detail, name="student_detail"),
    path("students/assign/", views.assign_student, name="assign"),
    path("my-guidance/", views.my_guidance, name="my_guidance"),
    path("my-guidance/tasks/<int:pk>/", views.update_task, name="update_task"),
]
