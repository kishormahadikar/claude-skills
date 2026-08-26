"""Notification model."""
from django.db import models
from django.contrib.auth import get_user_model

User = get_user_model()


class Notification(models.Model):
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    TYPES = [(INFO, "Info"), (WARNING, "Warning"), (ERROR, "Error")]

    recipient = models.ForeignKey(User, on_delete=models.CASCADE, related_name="notifications")
    notification_type = models.CharField(max_length=20, choices=TYPES, default=INFO)
    title = models.CharField(max_length=200)
    body = models.TextField()
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "notifications"
        ordering = ["-created_at"]

    def mark_read(self):
        self.is_read = True
        self.save(update_fields=["is_read"])
