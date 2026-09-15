from django.urls import path
from .views import PaymentViewSet

urlpatterns = [
    path("", PaymentViewSet.as_view({"get": "list", "post": "create"}), name="payments-list-create"),
    path("pay/", PaymentViewSet.as_view({"post": "pay"}), name="payments-pay"),
    path("analytics/", PaymentViewSet.as_view({"get": "analytics"}), name="payments-analytics"),
    path("<str:pk>/", PaymentViewSet.as_view({"get": "retrieve"}), name="payments-detail"),
    path("<str:pk>/approve/", PaymentViewSet.as_view({"post": "approve"}), name="payments-approve"),
    path("<str:pk>/reject/", PaymentViewSet.as_view({"post": "reject"}), name="payments-reject"),
    path("<str:pk>/refund/", PaymentViewSet.as_view({"post": "refund"}), name="payments-refund"),
    path("<str:pk>/receipt/", PaymentViewSet.as_view({"get": "receipt"}), name="payments-receipt"),
]
