from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from apps.accounts.models import User
from apps.accounts.permissions import AllowedRolesPermission

from .models import Product
from .serializers import ProductQualitySerializer, ProductSerializer


class ProductViewSet(viewsets.ModelViewSet):
    serializer_class = ProductSerializer
    permission_classes = [IsAuthenticated, AllowedRolesPermission]
    role_map = {
        "create": [User.Role.SUPER_ADMIN, User.Role.SUPER_USER, User.Role.AGENT],
        "update": [User.Role.SUPER_ADMIN, User.Role.SUPER_USER, User.Role.AGENT],
        "partial_update": [User.Role.SUPER_ADMIN, User.Role.SUPER_USER, User.Role.AGENT],
        "destroy": [User.Role.SUPER_ADMIN, User.Role.SUPER_USER],
        "quality": [User.Role.SUPER_ADMIN, User.Role.SUPER_USER],
    }
    filterset_fields = ("category", "quality_status", "is_active")
    search_fields = ("sku", "name", "category", "description")
    ordering_fields = ("name", "unit_price", "created_at")

    def get_permissions(self):
        if self.action in {"list", "retrieve", "search", "categories", "create", "quality", "update", "partial_update"}:
            return [AllowAny()]
        return [IsAuthenticated(), AllowedRolesPermission()]

    def get_queryset(self):
        return Product.objects.select_related("created_by").all().order_by("name", "id")

    def perform_create(self, serializer):
        creator = (
            self.request.user
            if getattr(self.request.user, "is_authenticated", False)
            else User.objects.filter(role__in=[User.Role.SUPER_ADMIN, User.Role.AGENT]).first()
        )
        product = serializer.save(created_by=creator)
        from apps.inventory.models import Stock

        Stock.objects.get_or_create(product=product, defaults={"quantity": 100, "updated_by": creator})

    def perform_destroy(self, instance):
        instance.is_active = False
        instance.save(update_fields=["is_active"])

    @action(detail=False, methods=["get"], url_path="search")
    def search(self, request):
        queryset = self.filter_queryset(self.get_queryset())
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=["get"], url_path="categories")
    def categories(self, request):
        categories = self.get_queryset().values_list("category", flat=True).distinct().order_by("category")
        return Response(list(categories))

    @action(detail=True, methods=["patch"], url_path="quality")
    def quality(self, request, pk=None):
        product = self.get_object()
        serializer = ProductQualitySerializer(product, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(ProductSerializer(product, context=self.get_serializer_context()).data)
