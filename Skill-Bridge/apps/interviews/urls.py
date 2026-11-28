from django.urls import path

from . import views

app_name = "interviews"

urlpatterns = [
    path("", views.question_bank, name="bank"),
    path("practice/<int:pk>/", views.practice, name="practice"),
    path("practice/custom/", views.practice, name="practice_custom"),
    path("feedback/<int:session_id>/", views.feedback_detail, name="feedback"),
    path("generate/", views.generate_questions, name="generate"),
    path("performance/", views.performance, name="performance"),
    path("review/", views.review_sessions, name="review"),
    path("review/<int:pk>/verify/", views.verify_feedback, name="verify"),
]
