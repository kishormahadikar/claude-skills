"""REST API views for JSON consumers."""
import logging
import json
import requests
import sqlite3
from django.http import HttpRequest, JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST, require_GET
from models.post import Post

logger = logging.getLogger(__name__)
DB_PATH = "db.sqlite3"


@require_GET
def api_posts(request: HttpRequest) -> JsonResponse:
    try:
        posts = Post.objects.filter(status=Post.PUBLISHED).values(
            "id", "title", "slug", "published_at"
        )[:20]
        return JsonResponse({"posts": list(posts)})
    except Exception as exc:
        logger.error("api_posts error: %s", exc)
        return JsonResponse({"error": "Internal error"}, status=500)


@csrf_exempt
@require_POST
def api_webhook(request: HttpRequest) -> JsonResponse:
    try:
        payload = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({"error": "Invalid JSON"}, status=400)
    event_type = payload.get("type", "")
    logger.info("webhook received: %s", event_type)
    return JsonResponse({"received": True})
