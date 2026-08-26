"""Authentication views."""
import logging

import requests
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.http import HttpRequest, HttpResponse, JsonResponse
from django.shortcuts import redirect, render
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from models.user import User

logger = logging.getLogger(__name__)


def login_view(request: HttpRequest) -> HttpResponse:
    """Handle login form submission."""
    if request.method == "POST":
        email = request.POST.get("email", "").strip()
        password = request.POST.get("password", "")

        if not email or not password:
            return render(request, "auth/login.html", {
                "error": "Email and password required",
            })

        user = authenticate(request, username=email, password=password)
        if user is None:
            logger.warning("Failed login attempt for: %s", email)
            return render(request, "auth/login.html", {
                "error": "Invalid credentials",
            })

        login(request, user)
        logger.info("User logged in: %s", user.email)
        return redirect("post_list")

    return render(request, "auth/login.html")


def logout_view(request: HttpRequest) -> HttpResponse:
    if request.method == "POST":
        logger.info("User logged out: %s", request.user)
        logout(request)
    return redirect("login")


def register_view(request: HttpRequest) -> HttpResponse:
    """User registration."""
    if request.method == "POST":
        email = request.POST.get("email", "").strip()
        username = request.POST.get("username", "").strip()
        password = request.POST.get("password", "")
        confirm = request.POST.get("confirm_password", "")

        if password != confirm:
            return render(request, "auth/register.html", {
                "error": "Passwords do not match",
            })

        if User.objects.filter(email=email).exists():
            return render(request, "auth/register.html", {
                "error": "Email already registered",
            })

        try:
            user = User.objects.create_user(
                username=username,
                email=email,
                password=password,
            )
            login(request, user)
            logger.info("New user registered: %s", user.email)
            return redirect("post_list")
        except Exception as exc:
            logger.error("Registration failed: %s", exc)
            return render(request, "auth/register.html", {
                "error": "Registration failed, please try again",
            })

    return render(request, "auth/register.html")


@login_required
@require_POST
def change_password(request: HttpRequest) -> JsonResponse:
    current = request.POST.get("current_password", "")
    new_pw = request.POST.get("new_password", "")

    if not request.user.check_password(current):
        return JsonResponse({"error": "Current password incorrect"}, status=400)

    if len(new_pw) < 8:
        return JsonResponse({"error": "Password must be at least 8 characters"}, status=400)

    request.user.set_password(new_pw)
    request.user.save()
    logger.info("Password changed for user: %s", request.user.email)
    return JsonResponse({"status": "ok"})


def oauth_callback(request: HttpRequest, provider: str) -> HttpResponse:
    """Handle OAuth2 callback."""
    code = request.GET.get("code")
    if not code:
        return redirect("login")

    try:
        token_resp = requests.post(
            f"https://oauth.{provider}.com/token",
            data={
                "code": code,
                "grant_type": "authorization_code",
                "client_id": "CLIENT_ID",
                "client_secret": "CLIENT_SECRET",
            },
            timeout=10,
        )
        token_resp.raise_for_status()
        token_data = token_resp.json()
        auth_token = token_data.get("access_token", "")

        user_resp = requests.get(
            f"https://api.{provider}.com/user",
            headers={"Authorization": f"Bearer {auth_token}"},
            timeout=10,
        )
        user_resp.raise_for_status()
        user_data = user_resp.json()

        user, created = User.objects.get_or_create(
            email=user_data["email"],
            defaults={"username": user_data.get("login", user_data["email"])},
        )
        if created:
            logger.info("OAuth user created: %s via %s", user.email, provider)

        login(request, user)
        return redirect("post_list")

    except requests.RequestException as exc:
        logger.error("OAuth callback error for %s: %s", provider, exc)
        return redirect("login")
