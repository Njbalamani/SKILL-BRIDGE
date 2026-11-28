from django.urls import path

from apps.core import admin_views as views

app_name = "admin_portal"

urlpatterns = [
    path("users/", views.users, name="users"),
    path("users/<int:pk>/update/", views.update_user, name="update_user"),
    path("catalogues/", views.catalogues, name="catalogues"),
    path("catalogues/<str:model>/<int:pk>/delete/", views.delete_catalogue, name="delete_catalogue"),
    path("mentors/", views.mentors, name="mentors"),
    path("activity/", views.activity, name="activity"),
    path("settings/", views.platform_settings, name="settings"),
]
