"""Login, registration and logout views."""

from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from apps.core.services.audit import log_action

from .forms import LoginForm, RegistrationForm


def login_view(request):
    if request.user.is_authenticated:
        return redirect("dashboard:home")
    form = LoginForm(request, data=request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = authenticate(request, username=form.cleaned_data["username"], password=form.cleaned_data["password"])
        if user is not None:
            login(request, user)
            log_action(user, "LOGIN", "Authentication", request=request, description="Successful sign in")
            messages.success(request, f"Welcome back, {user.full_name.split()[0]}!")
            return redirect("dashboard:home")
        messages.error(request, "Invalid email or password.")
    return render(request, "accounts/login.html", {"form": form})


def register_view(request):
    if request.user.is_authenticated:
        return redirect("dashboard:home")
    form = RegistrationForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        log_action(user, "REGISTER", "User", user.id, f"Registered as {user.role}", request)
        messages.success(request, "Your account is ready. You can now sign in.")
        return redirect("accounts:login")
    return render(request, "accounts/register.html", {"form": form})


@require_POST
@login_required
def logout_view(request):
    log_action(request.user, "LOGOUT", "Authentication", request=request)
    logout(request)
    messages.info(request, "You have been signed out.")
    return redirect("landing")
