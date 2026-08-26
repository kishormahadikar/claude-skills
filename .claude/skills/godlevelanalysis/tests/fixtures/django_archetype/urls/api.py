"""URL patterns for REST API v1 endpoints."""
from django.urls import path
from django.views.decorators.cache import cache_page, never_cache
from django.views.decorators.csrf import csrf_exempt
from views.api_views import (
    api_posts_list,
    api_post_detail,
    api_post_create,
    api_post_update,
    api_post_delete,
    api_comments_list,
    api_comment_create,
    api_comment_update,
    api_comment_delete,
    api_users_list,
    api_user_detail,
    api_user_follow,
    api_user_unfollow,
    api_tags_list,
    api_tag_detail,
    api_search,
    api_feed,
    api_trending,
    api_notifications,
    api_notification_mark_read,
    api_notification_mark_all_read,
    api_health,
    api_version,
    api_webhook,
    api_metrics,
)

app_name = "api"

# API versioning prefix is handled at project urls.py level

# Health & meta
meta_patterns = [
    path("health/", api_health, name="health"),
    path("version/", api_version, name="version"),
    path("metrics/", api_metrics, name="metrics"),
]

# Posts resource
post_patterns = [
    path("posts/", cache_page(60)(api_posts_list), name="posts_list"),
    path("posts/create/", never_cache(api_post_create), name="post_create"),
    path("posts/<int:pk>/", cache_page(60)(api_post_detail), name="post_detail"),
    path("posts/<int:pk>/update/", never_cache(api_post_update), name="post_update"),
    path("posts/<int:pk>/delete/", never_cache(api_post_delete), name="post_delete"),
]

# Comments resource
comment_patterns = [
    path("posts/<int:post_pk>/comments/", api_comments_list, name="comments_list"),
    path("posts/<int:post_pk>/comments/create/", never_cache(api_comment_create), name="comment_create"),
    path("comments/<int:pk>/update/", never_cache(api_comment_update), name="comment_update"),
    path("comments/<int:pk>/delete/", never_cache(api_comment_delete), name="comment_delete"),
]

# Users resource
user_patterns = [
    path("users/", api_users_list, name="users_list"),
    path("users/<str:username>/", api_user_detail, name="user_detail"),
    path("users/<str:username>/follow/", never_cache(api_user_follow), name="user_follow"),
    path("users/<str:username>/unfollow/", never_cache(api_user_unfollow), name="user_unfollow"),
]

# Tags resource
tag_patterns = [
    path("tags/", cache_page(300)(api_tags_list), name="tags_list"),
    path("tags/<slug:slug>/", cache_page(300)(api_tag_detail), name="tag_detail"),
]

# Discovery & social
discovery_patterns = [
    path("search/", api_search, name="search"),
    path("feed/", api_feed, name="feed"),
    path("trending/", cache_page(60)(api_trending), name="trending"),
]

# Notifications
notification_patterns = [
    path("notifications/", api_notifications, name="notifications"),
    path("notifications/<int:pk>/read/", never_cache(api_notification_mark_read), name="notification_read"),
    path("notifications/read-all/", never_cache(api_notification_mark_all_read), name="notification_read_all"),
]

# Webhook (CSRF exempt — signed payloads)
webhook_patterns = [
    path("webhooks/", csrf_exempt(api_webhook), name="webhook"),
]

urlpatterns = (
    meta_patterns
    + post_patterns
    + comment_patterns
    + user_patterns
    + tag_patterns
    + discovery_patterns
    + notification_patterns
    + webhook_patterns
)
