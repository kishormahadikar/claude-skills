"""Media file model."""
import os
from django.db import models
from django.contrib.auth import get_user_model

User = get_user_model()


def upload_path(instance, filename):
    ext = os.path.splitext(filename)[1].lower()
    return f"uploads/{instance.media_type}/{instance.uploaded_by.id}/{filename}"


class MediaFile(models.Model):
    IMAGE = "image"
    VIDEO = "video"
    DOCUMENT = "document"
    MEDIA_TYPES = [(IMAGE, "Image"), (VIDEO, "Video"), (DOCUMENT, "Document")]

    uploaded_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name="media_files")
    media_type = models.CharField(max_length=20, choices=MEDIA_TYPES)
    file = models.FileField(upload_to=upload_path)
    original_name = models.CharField(max_length=255)
    file_size = models.PositiveIntegerField()
    content_type = models.CharField(max_length=100)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "media_files"
        ordering = ["-created_at"]

    def __str__(self):
        return self.original_name
