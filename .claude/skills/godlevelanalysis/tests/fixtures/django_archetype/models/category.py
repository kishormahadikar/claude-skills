"""Category model with hierarchical taxonomy support."""
from __future__ import annotations

from django.db import models
from django.db.models import Count
from django.utils.text import slugify


class CategoryManager(models.Manager):
    """Custom manager for category queries."""

    def get_queryset(self):
        return super().get_queryset().select_related("parent")

    def roots(self):
        """Return only root categories (no parent)."""
        return self.filter(parent__isnull=True)

    def with_post_count(self):
        """Annotate each category with its post count."""
        return self.annotate(post_count=Count("posts"))

    def active(self):
        return self.filter(is_active=True)


class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    parent = models.ForeignKey(
        "self",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="children",
    )
    icon = models.CharField(max_length=50, blank=True, help_text="CSS icon class name")
    color = models.CharField(max_length=7, blank=True, help_text="Hex color code #RRGGBB")
    sort_order = models.PositiveIntegerField(default=0, db_index=True)
    is_active = models.BooleanField(default=True)
    is_featured = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = CategoryManager()

    class Meta:
        db_table = "categories"
        ordering = ["sort_order", "name"]
        verbose_name_plural = "categories"
        indexes = [
            models.Index(fields=["slug"]),
            models.Index(fields=["is_active", "sort_order"]),
        ]

    def __str__(self) -> str:
        if self.parent:
            return f"{self.parent.name} / {self.name}"
        return self.name

    def save(self, *args, **kwargs) -> None:
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def get_ancestors(self) -> list["Category"]:
        """Return list of ancestor categories from root to parent."""
        ancestors: list[Category] = []
        current = self.parent
        while current is not None:
            ancestors.insert(0, current)
            current = current.parent
        return ancestors

    def get_breadcrumb(self) -> list[str]:
        """Return full breadcrumb names from root to self."""
        return [c.name for c in self.get_ancestors()] + [self.name]

    def is_descendant_of(self, other: "Category") -> bool:
        """Return True if self is a descendant of other."""
        return other in self.get_ancestors()

    def get_root(self) -> "Category":
        """Return the root category in this subtree."""
        if self.parent is None:
            return self
        return self.parent.get_root()
