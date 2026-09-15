from django.db.models import F
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.accounts.models import User
from apps.accounts.permissions import AllowedRolesPermission

from .models import Stock, StockMovement
from .serializers import StockMovementSerializer, StockSerializer, StockUpdateSerializer


class StockViewSet(viewsets.ModelViewSet):
    serializer_class = StockSerializer
    permission_classes = [IsAuthenticated, AllowedRolesPermission]
    role_map = {
        "list": [User.Role.SUPER_ADMIN, User.Role.SUPER_USER, User.Role.AGENT],
        "retrieve": [User.Role.SUPER_ADMIN, User.Role.SUPER_USER, User.Role.AGENT],
        "create": [User.Role.SUPER_ADMIN, User.Role.SUPER_USER],
        "update": [User.Role.SUPER_ADMIN, User.Role.SUPER_USER],
        "partial_update": [User.Role.SUPER_ADMIN, User.Role.SUPER_USER],
        "destroy": [User.Role.SUPER_ADMIN, User.Role.SUPER_USER],
        "low": [User.Role.SUPER_ADMIN, User.Role.SUPER_USER],
        "update_stock": [User.Role.SUPER_ADMIN, User.Role.SUPER_USER, User.Role.AGENT],
    }
    filterset_fields = ("status", "product__category")
    search_fields = ("product__sku", "product__name", "location")
    ordering_fields = ("quantity", "updated_at", "product__name")

    def get_queryset(self):
        return Stock.objects.select_related("product", "updated_by").all().order_by("product__name", "id")

    def perform_create(self, serializer):
        serializer.save(updated_by=self.request.user)

    def perform_update(self, serializer):
        serializer.save(updated_by=self.request.user)

    def perform_destroy(self, instance):
        instance.status = Stock.Status.INACTIVE
        instance.save(update_fields=["status"])

    @action(detail=False, methods=["get"], url_path="low")
    def low(self, request):
        queryset = self.get_queryset().filter(status=Stock.Status.ACTIVE, quantity__lte=F("reorder_level"))
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=["post"], url_path="update")
    def update_stock(self, request, pk=None):
        stock = self.get_object()
        serializer = StockUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        previous_quantity = stock.quantity
        new_quantity = serializer.validated_data["quantity"]
        quantity_change = new_quantity - previous_quantity

        if quantity_change > 0:
            movement_type = StockMovement.MovementType.INCREASE
        elif quantity_change < 0:
            movement_type = StockMovement.MovementType.DECREASE
        else:
            movement_type = StockMovement.MovementType.ADJUSTMENT

        stock.quantity = new_quantity
        stock.updated_by = request.user
        stock.save()

        if quantity_change != 0 or serializer.validated_data.get("notes"):
            StockMovement.objects.create(
                stock=stock,
                movement_type=movement_type,
                previous_quantity=previous_quantity,
                quantity_change=quantity_change,
                new_quantity=new_quantity,
                notes=serializer.validated_data.get("notes", ""),
                updated_by=request.user,
            )

        return Response(self.get_serializer(stock).data)


class StockMovementViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = StockMovementSerializer
    permission_classes = [IsAuthenticated, AllowedRolesPermission]
    role_map = {
        "list": [User.Role.SUPER_ADMIN],
        "retrieve": [User.Role.SUPER_ADMIN],
    }
    filterset_fields = ("movement_type", "stock__product")
    search_fields = ("stock__product__sku", "stock__product__name", "notes")
    ordering_fields = ("created_at", "new_quantity")

    def get_queryset(self):
        return StockMovement.objects.select_related("stock__product", "updated_by").all()
