"""URL configuration."""
from django.contrib import admin
from django.urls import path, include

from views.auth_views import login_view, logout_view, register_view, change_password, oauth_callback
from views.post_views import post_list, post_detail, post_create, post_publish

urlpatterns = [
    # Admin
    path("admin/", admin.site.urls),

    # Auth
    path("login/", login_view, name="login"),
    path("logout/", logout_view, name="logout"),
    path("register/", register_view, name="register"),
    path("auth/password/change/", change_password, name="change_password"),
    path("auth/oauth/<str:provider>/callback/", oauth_callback, name="oauth_callback"),

    # Posts
    path("", post_list, name="post_list"),
    path("posts/new/", post_create, name="post_create"),
    path("posts/<slug:slug>/", post_detail, name="post_detail"),
    path("posts/<int:pk>/publish/", post_publish, name="post_publish"),
]
