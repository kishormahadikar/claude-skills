"""URL patterns for authentication and account management."""
from django.urls import path
from django.contrib.auth.decorators import login_required
from django.views.decorators.cache import never_cache
from django.views.decorators.debug import sensitive_post_parameters
from views.auth_views import (
    login_view,
    logout_view,
    register_view,
    email_verify,
    email_verify_resend,
    password_reset_request,
    password_reset_confirm,
    password_change,
    two_factor_setup,
    two_factor_verify,
    two_factor_disable,
    oauth_begin,
    oauth_callback,
    oauth_disconnect,
    profile_view,
    profile_edit,
    account_sessions,
    account_session_revoke,
    account_security,
    api_token_list,
    api_token_create,
    api_token_revoke,
    magic_link_request,
    magic_link_verify,
)

app_name = "auth"

# Session patterns
session_patterns = [
    path("login/", never_cache(sensitive_post_parameters("password")(login_view)), name="login"),
    path("logout/", never_cache(logout_view), name="logout"),
    path("register/", never_cache(sensitive_post_parameters("password", "password2")(register_view)), name="register"),
    path("magic-link/", magic_link_request, name="magic_link_request"),
    path("magic-link/verify/<str:token>/", magic_link_verify, name="magic_link_verify"),
]

# Email verification
email_patterns = [
    path("email/verify/<str:key>/", email_verify, name="email_verify"),
    path("email/verify/resend/", login_required(email_verify_resend), name="email_verify_resend"),
]

# Password management
password_patterns = [
    path("password/reset/", password_reset_request, name="password_reset_request"),
    path(
        "password/reset/<uidb64>/<token>/",
        password_reset_confirm,
        name="password_reset_confirm",
    ),
    path(
        "password/change/",
        login_required(never_cache(sensitive_post_parameters("old_password", "new_password1")(password_change))),
        name="password_change",
    ),
]

# Two-factor authentication
two_factor_patterns = [
    path("2fa/setup/", login_required(two_factor_setup), name="two_factor_setup"),
    path("2fa/verify/", login_required(two_factor_verify), name="two_factor_verify"),
    path("2fa/disable/", login_required(two_factor_disable), name="two_factor_disable"),
]

# OAuth / social login
oauth_patterns = [
    path("oauth/<str:provider>/begin/", oauth_begin, name="oauth_begin"),
    path("oauth/<str:provider>/callback/", oauth_callback, name="oauth_callback"),
    path("oauth/<str:provider>/disconnect/", login_required(oauth_disconnect), name="oauth_disconnect"),
]

# Profile & account settings
profile_patterns = [
    path("profile/", login_required(profile_view), name="profile"),
    path("profile/edit/", login_required(profile_edit), name="profile_edit"),
    path("account/sessions/", login_required(account_sessions), name="account_sessions"),
    path("account/sessions/<str:session_key>/revoke/", login_required(account_session_revoke), name="session_revoke"),
    path("account/security/", login_required(account_security), name="account_security"),
]

# API token management
api_token_patterns = [
    path("tokens/", login_required(api_token_list), name="api_token_list"),
    path("tokens/new/", login_required(api_token_create), name="api_token_create"),
    path("tokens/<str:token_id>/revoke/", login_required(api_token_revoke), name="api_token_revoke"),
]

urlpatterns = (
    session_patterns
    + email_patterns
    + password_patterns
    + two_factor_patterns
    + oauth_patterns
    + profile_patterns
    + api_token_patterns
)
