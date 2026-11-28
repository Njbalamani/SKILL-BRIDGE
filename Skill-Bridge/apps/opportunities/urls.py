from django.urls import path

from . import views

app_name = "opportunities"

urlpatterns = [
    path("", views.portal, name="portal"),
    path("<str:kind>/<int:pk>/", views.detail, name="detail"),
    path("<str:kind>/<int:pk>/save/", views.save_opportunity, name="save"),
    path("<str:kind>/<int:pk>/apply/", views.apply, name="apply"),
    path("applications/<int:pk>/status/", views.update_status, name="update_status"),
    path("manage/", views.manage, name="manage"),
    path("manage/<str:kind>/new/", views.manage, name="manage_new"),
    path("manage/<str:kind>/<int:pk>/edit/", views.manage, name="manage_edit"),
    path("manage/<str:kind>/<int:pk>/delete/", views.delete_opportunity, name="manage_delete"),
]
