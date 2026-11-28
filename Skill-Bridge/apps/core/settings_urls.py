from django.urls import path

from . import views

app_name = "settings_portal"

urlpatterns = [path("", views.settings_page, name="settings")]
