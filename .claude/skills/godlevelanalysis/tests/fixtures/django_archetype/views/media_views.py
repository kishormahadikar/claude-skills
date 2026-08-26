"""Media upload and management views."""
import logging
import requests
from django.contrib.auth.decorators import login_required
from django.http import HttpRequest, HttpResponse, JsonResponse
from django.shortcuts import render
from django.views.decorators.http import require_POST, require_GET
from models.media import MediaFile

logger = logging.getLogger(__name__)
MAX_FILE_SIZE = 50 * 1024 * 1024  # 50MB


@login_required
@require_POST
def upload_media(request: HttpRequest) -> JsonResponse:
    if "file" not in request.FILES:
        return JsonResponse({"error": "No file provided"}, status=400)
    f = request.FILES["file"]
    if f.size > MAX_FILE_SIZE:
        return JsonResponse({"error": "File too large"}, status=400)
    media = MediaFile.objects.create(
        uploaded_by=request.user,
        media_type=_detect_media_type(f.content_type),
        file=f,
        original_name=f.name,
        file_size=f.size,
        content_type=f.content_type,
    )
    logger.info("Media uploaded: %s by %s", media.original_name, request.user.email)
    return JsonResponse({"id": media.id, "url": media.file.url})


def _detect_media_type(content_type: str) -> str:
    if content_type.startswith("image/"):
        return MediaFile.IMAGE
    if content_type.startswith("video/"):
        return MediaFile.VIDEO
    return MediaFile.DOCUMENT
