from django.urls import path
from .views import BillViewSet

urlpatterns = [
    path("", BillViewSet.as_view({"get": "list", "post": "create"}), name="bills-list-create"),
    path("create/", BillViewSet.as_view({"post": "create"}), name="bills-create"),
    path("request/", BillViewSet.as_view({"post": "request_bill"}), name="bills-request"),
    path("mine/", BillViewSet.as_view({"get": "mine"}), name="bills-mine"),
    path("<str:pk>/", BillViewSet.as_view({
        "get": "retrieve",
        "put": "update",
        "patch": "partial_update",
        "delete": "destroy",
    }), name="bills-detail"),
    path("<str:pk>/pay/", BillViewSet.as_view({"post": "pay"}), name="bills-pay"),
    path("<str:pk>/approve/", BillViewSet.as_view({"post": "approve"}), name="bills-approve"),
    path("<str:pk>/reject/", BillViewSet.as_view({"post": "reject"}), name="bills-reject"),
    path("<str:pk>/mark-paid/", BillViewSet.as_view({"post": "mark_paid"}), name="bills-mark-paid"),
    path("<str:pk>/receipt/", BillViewSet.as_view({"get": "receipt"}), name="bills-receipt"),
    path("<str:pk>/download/", BillViewSet.as_view({"get": "download"}), name="bills-download"),
]

