from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import (
    AdminCreateUserAPIView,
    ChangePasswordAPIView,
    CustomTokenRefreshView,
    LoginAPIView,
    LogoutAPIView,
    ProfileAPIView,
    RegisterAPIView,
    ResendEmailOtpAPIView,
    ResendPhoneOtpAPIView,
    SessionAPIView,
    UserViewSet,
    VerifyEmailOtpAPIView,
    VerifyPhoneOtpAPIView,
)

router = DefaultRouter()
router.register("users", UserViewSet, basename="user")

urlpatterns = [
    path("register/", RegisterAPIView.as_view(), name="auth-register"),
    path("verify-email-otp/", VerifyEmailOtpAPIView.as_view(), name="auth-verify-email-otp"),
    path("verify-phone-otp/", VerifyPhoneOtpAPIView.as_view(), name="auth-verify-phone-otp"),
    path("resend-email-otp/", ResendEmailOtpAPIView.as_view(), name="auth-resend-email-otp"),
    path("resend-phone-otp/", ResendPhoneOtpAPIView.as_view(), name="auth-resend-phone-otp"),
    path("login/", LoginAPIView.as_view(), name="auth-login"),
    path("refresh/", CustomTokenRefreshView.as_view(), name="auth-refresh"),
    path("token/refresh/", CustomTokenRefreshView.as_view(), name="auth-token-refresh"),
    path("logout/", LogoutAPIView.as_view(), name="auth-logout"),
    path("session/", SessionAPIView.as_view(), name="auth-session"),
    path("profile/", ProfileAPIView.as_view(), name="auth-profile"),
    path("change-password/", ChangePasswordAPIView.as_view(), name="auth-change-password"),
    path("admin/create-user/", AdminCreateUserAPIView.as_view(), name="auth-admin-create-user"),
    path("", include(router.urls)),
]
