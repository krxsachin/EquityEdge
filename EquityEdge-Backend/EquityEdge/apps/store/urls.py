from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import CustomerProfileViewSet, StoreViewSet

router = DefaultRouter()
router.register("stores", StoreViewSet, basename="store")
router.register("customers", CustomerProfileViewSet, basename="customer-profile")

urlpatterns = [
    path("", include(router.urls)),
]
