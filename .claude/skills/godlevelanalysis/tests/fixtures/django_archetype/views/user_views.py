"""User profile and settings views."""
import logging
import requests
from django.contrib.auth.decorators import login_required
from django.http import HttpRequest, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, render
from django.views.decorators.http import require_POST
from models.user import User

logger = logging.getLogger(__name__)


@login_required
def profile_view(request: HttpRequest) -> HttpResponse:
    return render(request, "users/profile.html", {"user": request.user})


@login_required
@require_POST
def update_bio(request: HttpRequest) -> JsonResponse:
    bio = request.POST.get("bio", "").strip()
    if len(bio) > 500:
        return JsonResponse({"error": "Bio too long"}, status=400)
    request.user.bio = bio
    request.user.save(update_fields=["bio"])
    logger.info("Bio updated for user %s", request.user.email)
    return JsonResponse({"status": "ok"})


def fetch_user_avatar(user_id: int) -> str:
    try:
        resp = requests.get(f"https://api.example.com/users/{user_id}/avatar", timeout=5)
        resp.raise_for_status()
        return resp.json().get("url", "")
    except requests.RequestException as exc:
        logger.warning("avatar fetch failed: %s", exc)
        return ""
