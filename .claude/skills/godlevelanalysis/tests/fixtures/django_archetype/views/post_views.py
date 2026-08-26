"""Post-related views."""
import logging

import requests
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.http import HttpRequest, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods

from models.post import Post, Tag
from models.user import User

logger = logging.getLogger(__name__)


def post_list(request: HttpRequest) -> HttpResponse:
    """List published posts with pagination."""
    try:
        posts = Post.objects.filter(status=Post.PUBLISHED).select_related("author")
        paginator = Paginator(posts, 10)
        page_number = request.GET.get("page", 1)
        page = paginator.get_page(page_number)
        return render(request, "posts/list.html", {"page": page})
    except Exception as exc:
        logger.error("post_list error: %s", exc)
        return HttpResponse("Internal error", status=500)


def post_detail(request: HttpRequest, slug: str) -> HttpResponse:
    """Show a single post."""
    post = get_object_or_404(Post, slug=slug, status=Post.PUBLISHED)
    comments = post.comments.filter(is_approved=True).select_related("author")
    return render(request, "posts/detail.html", {
        "post": post,
        "comments": comments,
    })


@login_required
@require_http_methods(["GET", "POST"])
def post_create(request: HttpRequest) -> HttpResponse:
    """Create a new post."""
    if request.method == "POST":
        title = request.POST.get("title", "").strip()
        body = request.POST.get("body", "").strip()
        if not title or not body:
            return render(request, "posts/create.html", {
                "error": "Title and body are required",
            })
        import re
        from django.utils.text import slugify
        slug = slugify(title)
        if Post.objects.filter(slug=slug).exists():
            slug = f"{slug}-{Post.objects.count()}"
        post = Post.objects.create(
            author=request.user,
            title=title,
            slug=slug,
            body=body,
            status=Post.DRAFT,
        )
        logger.info("Post created: %s by %s", post.slug, request.user.email)
        return redirect("post_detail", slug=post.slug)

    return render(request, "posts/create.html")


@login_required
@require_http_methods(["POST"])
def post_publish(request: HttpRequest, pk: int) -> HttpResponse:
    """Publish a draft post."""
    post = get_object_or_404(Post, pk=pk, author=request.user)
    if post.status != Post.DRAFT:
        return JsonResponse({"error": "Post is not a draft"}, status=400)
    post.publish()
    logger.info("Post published: %s", post.slug)
    return redirect("post_detail", slug=post.slug)


def fetch_oembed(url: str) -> dict:
    """Fetch oEmbed data for an external URL."""
    try:
        resp = requests.get(
            "https://oembed.com/providers.json",
            params={"url": url, "format": "json"},
            timeout=5,
        )
        resp.raise_for_status()
        return resp.json()
    except requests.RequestException as exc:
        logger.warning("oEmbed fetch failed for %s: %s", url, exc)
        return {}
