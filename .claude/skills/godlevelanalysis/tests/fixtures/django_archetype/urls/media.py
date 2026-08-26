"""URL patterns for media upload, processing and delivery."""
from django.urls import path
from django.contrib.auth.decorators import login_required, permission_required
from django.views.decorators.cache import cache_page, never_cache
from views.media_views import (
    upload_media,
    upload_media_chunked,
    upload_media_finalize,
    media_list,
    media_detail,
    media_update,
    media_delete,
    media_download,
    media_thumbnail,
    media_preview,
    media_transcode,
    media_transcode_status,
    media_bulk_delete,
    media_bulk_tag,
    media_usage,
    media_search,
    media_by_tag,
    media_stats,
    media_presigned_url,
    media_cdn_purge,
    media_analyze,
    media_caption,
    media_watermark,
    media_resize,
    media_convert,
    media_embed_code,
)

app_name = "media"

# Upload patterns
upload_patterns = [
    path("upload/", login_required(never_cache(upload_media)), name="upload"),
    path("upload/chunked/", login_required(never_cache(upload_media_chunked)), name="upload_chunked"),
    path("upload/finalize/<str:upload_id>/", login_required(upload_media_finalize), name="upload_finalize"),
    path("presigned/", login_required(media_presigned_url), name="presigned_url"),
]

# Media CRUD patterns
crud_patterns = [
    path("", login_required(media_list), name="list"),
    path("search/", login_required(media_search), name="search"),
    path("tag/<slug:tag>/", media_by_tag, name="by_tag"),
    path("<int:pk>/", cache_page(300)(media_detail), name="detail"),
    path("<int:pk>/edit/", login_required(never_cache(media_update)), name="update"),
    path("<int:pk>/delete/", login_required(media_delete), name="delete"),
    path("<int:pk>/download/", login_required(media_download), name="download"),
    path("<int:pk>/embed/", media_embed_code, name="embed_code"),
    path("<int:pk>/stats/", login_required(media_stats), name="stats"),
    path("<int:pk>/usage/", login_required(media_usage), name="usage"),
]

# Delivery patterns
delivery_patterns = [
    path("<int:pk>/thumbnail/<int:width>x<int:height>/", cache_page(3600)(media_thumbnail), name="thumbnail"),
    path("<int:pk>/preview/", cache_page(60)(media_preview), name="preview"),
]

# Processing patterns
processing_patterns = [
    path("<int:pk>/transcode/", login_required(media_transcode), name="transcode"),
    path("<int:pk>/transcode/status/", login_required(media_transcode_status), name="transcode_status"),
    path("<int:pk>/resize/", login_required(media_resize), name="resize"),
    path("<int:pk>/convert/", login_required(media_convert), name="convert"),
    path("<int:pk>/watermark/", login_required(media_watermark), name="watermark"),
    path("<int:pk>/caption/", login_required(media_caption), name="caption"),
    path("<int:pk>/analyze/", login_required(media_analyze), name="analyze"),
]

# Bulk operations
bulk_patterns = [
    path("bulk/delete/", login_required(media_bulk_delete), name="bulk_delete"),
    path("bulk/tag/", login_required(media_bulk_tag), name="bulk_tag"),
]

# Admin patterns
admin_patterns = [
    path("cdn/purge/", permission_required("media.purge_cdn")(media_cdn_purge), name="cdn_purge"),
]

urlpatterns = (
    upload_patterns
    + crud_patterns
    + delivery_patterns
    + processing_patterns
    + bulk_patterns
    + admin_patterns
)
