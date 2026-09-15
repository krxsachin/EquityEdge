from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import BillViewSet, OrderViewSet, PaymentViewSet

router = DefaultRouter()
router.register("orders", OrderViewSet, basename="order")
router.register("bills", BillViewSet, basename="bill")
router.register("payments", PaymentViewSet, basename="payment")

urlpatterns = [
    path("", include(router.urls)),
]
