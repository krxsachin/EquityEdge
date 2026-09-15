from django.contrib import admin
from django.http import JsonResponse
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularRedocView, SpectacularSwaggerView

from apps.accounts.views import (
    AdminCreateUserAPIView,
    AdminUserListAPIView,
    AdminUserStatusAPIView,
    ApproveAgentAPIView,
    CreateSuperUserAPIView,
    DashboardOverviewAPIView,
    PendingAgentsAPIView,
    RejectAgentAPIView,
)
from apps.store.views_public import PublicStoreListView


def healthcheck(_request):
    return JsonResponse({"status": "ok", "service": "equityedge-backend"})


urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/health/", healthcheck, name="healthcheck"),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
    path("api/redoc/", SpectacularRedocView.as_view(url_name="schema"), name="redoc"),
    path("api/auth/", include("apps.accounts.urls")),
    # Admin & Approval Workflow APIs
    path("api/admin/pending-agents/", PendingAgentsAPIView.as_view(), name="admin-pending-agents"),
    path("api/admin/agents/<str:id>/approve/", ApproveAgentAPIView.as_view(), name="admin-approve-agent"),
    path("api/admin/agents/<str:id>/reject/", RejectAgentAPIView.as_view(), name="admin-reject-agent"),
    path("api/admin/create-super-user/", CreateSuperUserAPIView.as_view(), name="admin-create-super-user"),
    path("api/admin/create-user/", AdminCreateUserAPIView.as_view(), name="admin-create-user"),
    path("api/admin/users/", AdminUserListAPIView.as_view(), name="admin-users-list"),
    path("api/admin/users/<str:id>/status/", AdminUserStatusAPIView.as_view(), name="admin-user-status"),
    path("api/dashboard/overview/", DashboardOverviewAPIView.as_view(), name="dashboard-overview"),
    path("api/market/", include("apps.market.urls")),
    path("api/products/", include("apps.products.urls")),
    path("api/inventory/", include("apps.inventory.urls")),
    path("api/billing/", include("apps.billing.urls")),
    path("api/bills/", include("apps.billing.urls_bills")),
    path("api/payments/", include("apps.billing.urls_payments")),
    path("api/stores/", PublicStoreListView.as_view(), name="public-stores"),
    path("api/store/", include("apps.store.urls")),
]
