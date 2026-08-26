"""URL patterns for post-related views."""
from django.urls import path, include
from django.contrib.auth.decorators import login_required, permission_required
from django.views.decorators.cache import cache_page
from django.views.decorators.vary import vary_on_cookie
from views.post_views import (
    post_list,
    post_detail,
    post_create,
    post_update,
    post_delete,
    post_publish,
    post_unpublish,
    post_archive,
    post_restore,
    post_duplicate,
    post_like,
    post_unlike,
    post_bookmark,
    post_featured,
    post_search,
    post_tag_list,
    post_by_author,
    post_by_category,
    post_feed,
    post_export,
    post_import,
    post_preview,
    post_revisions,
    post_revision_detail,
    post_comment_list,
    post_comment_create,
    post_comment_delete,
    post_stats,
    post_report,
    post_share,
)

app_name = "posts"

# Cache timeout constants
CACHE_SHORT = 60 * 5       # 5 minutes
CACHE_MEDIUM = 60 * 60     # 1 hour
CACHE_LONG = 60 * 60 * 24  # 24 hours

# Public read-only patterns — heavily cached
public_patterns = [
    path("", cache_page(CACHE_SHORT)(vary_on_cookie(post_list)), name="list"),
    path("search/", post_search, name="search"),
    path("feed/", cache_page(CACHE_LONG)(post_feed), name="feed"),
    path("tags/", cache_page(CACHE_MEDIUM)(post_tag_list), name="tag_list"),
    path("by-author/<str:username>/", post_by_author, name="by_author"),
    path("by-category/<slug:category>/", post_by_category, name="by_category"),
    path("<slug:slug>/", cache_page(CACHE_SHORT)(vary_on_cookie(post_detail)), name="detail"),
    path("<slug:slug>/preview/", post_preview, name="preview"),
    path("<slug:slug>/share/", post_share, name="share"),
    path("<slug:slug>/stats/", post_stats, name="stats"),
]

# Authenticated user patterns
auth_patterns = [
    path("new/", login_required(post_create), name="create"),
    path("<int:pk>/edit/", login_required(post_update), name="update"),
    path("<int:pk>/delete/", login_required(post_delete), name="delete"),
    path("<int:pk>/duplicate/", login_required(post_duplicate), name="duplicate"),
    path("<int:pk>/like/", login_required(post_like), name="like"),
    path("<int:pk>/unlike/", login_required(post_unlike), name="unlike"),
    path("<int:pk>/bookmark/", login_required(post_bookmark), name="bookmark"),
    path("<int:pk>/report/", login_required(post_report), name="report"),
    path("<int:pk>/export/", login_required(post_export), name="export"),
    path("<int:pk>/import/", login_required(post_import), name="import"),
    path("<int:pk>/revisions/", login_required(post_revisions), name="revisions"),
    path("<int:pk>/revisions/<int:rev_id>/", login_required(post_revision_detail), name="revision_detail"),
    path("<int:pk>/comments/", login_required(post_comment_list), name="comment_list"),
    path("<int:pk>/comments/new/", login_required(post_comment_create), name="comment_create"),
    path("<int:pk>/comments/<int:comment_id>/delete/", login_required(post_comment_delete), name="comment_delete"),
]

# Editor/moderator patterns
editor_patterns = [
    path("<int:pk>/publish/", permission_required("posts.publish_post")(post_publish), name="publish"),
    path("<int:pk>/unpublish/", permission_required("posts.publish_post")(post_unpublish), name="unpublish"),
    path("<int:pk>/archive/", permission_required("posts.archive_post")(post_archive), name="archive"),
    path("<int:pk>/restore/", permission_required("posts.archive_post")(post_restore), name="restore"),
    path("<int:pk>/feature/", permission_required("posts.feature_post")(post_featured), name="feature"),
]

urlpatterns = [
    path("", include(public_patterns)),
    path("", include(auth_patterns)),
    path("editorial/", include(editor_patterns)),
]
