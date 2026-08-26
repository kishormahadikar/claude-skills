"""URL patterns for user profile and social features."""
from django.urls import path
from django.contrib.auth.decorators import login_required
from django.views.decorators.cache import cache_page, never_cache
from views.user_views import (
    profile_view,
    profile_public,
    update_bio,
    update_avatar,
    follow_user,
    unfollow_user,
    followers_list,
    following_list,
    block_user,
    unblock_user,
    blocked_list,
    mute_user,
    unmute_user,
    user_posts,
    user_bookmarks,
    user_likes,
    user_activity,
    user_search,
    user_suggestions,
    user_report,
)

app_name = "users"

# Constant
PROFILE_CACHE = 60 * 5

# Public profile patterns
public_patterns = [
    path("search/", user_search, name="search"),
    path("suggestions/", login_required(user_suggestions), name="suggestions"),
    path("<str:username>/", cache_page(PROFILE_CACHE)(profile_public), name="public_profile"),
    path("<str:username>/posts/", user_posts, name="user_posts"),
    path("<str:username>/followers/", followers_list, name="followers"),
    path("<str:username>/following/", following_list, name="following"),
]

# Authenticated patterns
auth_patterns = [
    path("me/", login_required(profile_view), name="profile"),
    path("me/bio/", login_required(never_cache(update_bio)), name="update_bio"),
    path("me/avatar/", login_required(never_cache(update_avatar)), name="update_avatar"),
    path("me/bookmarks/", login_required(user_bookmarks), name="bookmarks"),
    path("me/likes/", login_required(user_likes), name="likes"),
    path("me/activity/", login_required(user_activity), name="activity"),
]

# Social interaction patterns
social_patterns = [
    path("<str:username>/follow/", login_required(follow_user), name="follow"),
    path("<str:username>/unfollow/", login_required(unfollow_user), name="unfollow"),
    path("<str:username>/block/", login_required(block_user), name="block"),
    path("<str:username>/unblock/", login_required(unblock_user), name="unblock"),
    path("<str:username>/mute/", login_required(mute_user), name="mute"),
    path("<str:username>/unmute/", login_required(unmute_user), name="unmute"),
    path("<str:username>/report/", login_required(user_report), name="report"),
    path("blocked/", login_required(blocked_list), name="blocked_list"),
]

urlpatterns = public_patterns + auth_patterns + social_patterns
