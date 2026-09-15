from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from apps.accounts.models import User
from apps.accounts.permissions import AllowedRolesPermission

from .models import CustomerProfile, Store
from .serializers import CustomerProfileSerializer, LoyaltySerializer, StoreSerializer


class StoreViewSet(viewsets.ModelViewSet):
    serializer_class = StoreSerializer
    permission_classes = [IsAuthenticated, AllowedRolesPermission]
    role_map = {
        "list": [User.Role.SUPER_ADMIN, User.Role.SUPER_USER, User.Role.AGENT],
        "retrieve": [User.Role.SUPER_ADMIN, User.Role.SUPER_USER, User.Role.AGENT],
        "create": [User.Role.SUPER_ADMIN, User.Role.SUPER_USER],
        "update": [User.Role.SUPER_ADMIN, User.Role.SUPER_USER],
        "partial_update": [User.Role.SUPER_ADMIN, User.Role.SUPER_USER],
        "destroy": [User.Role.SUPER_ADMIN, User.Role.SUPER_USER],
    }
    filterset_fields = ("status", "manager")
    search_fields = ("name", "store_id", "location", "address", "owner", "email", "phone", "manager__full_name")
    ordering_fields = ("name", "store_id", "status", "created_at", "updated_at")

    def get_queryset(self):
        qs = Store.objects.select_related("manager").all()
        status_param = self.request.query_params.get("status")
        if status_param and status_param.lower() != "all":
            for choice in Store.Status.values:
                if choice.lower() == status_param.lower():
                    qs = qs.filter(status=choice)
                    break
        return qs

    def perform_create(self, serializer):
        manager = (
            self.request.user
            if getattr(self.request.user, "is_authenticated", False)
            else User.objects.filter(role__in=[User.Role.AGENT, User.Role.SUPER_ADMIN]).first()
        )
        serializer.save(manager=serializer.validated_data.get("manager") or manager)

    def perform_destroy(self, instance):
        instance.delete()


class CustomerProfileViewSet(viewsets.ModelViewSet):
    serializer_class = CustomerProfileSerializer
    permission_classes = [IsAuthenticated, AllowedRolesPermission]
    role_map = {
        "list": [User.Role.SUPER_ADMIN, User.Role.SUPER_USER],
        "retrieve": [User.Role.SUPER_ADMIN, User.Role.SUPER_USER],
        "create": [User.Role.SUPER_ADMIN, User.Role.SUPER_USER],
        "update": [User.Role.SUPER_ADMIN, User.Role.SUPER_USER],
        "partial_update": [User.Role.SUPER_ADMIN, User.Role.SUPER_USER],
        "destroy": [User.Role.SUPER_ADMIN, User.Role.SUPER_USER],
        "by_store": [User.Role.SUPER_ADMIN, User.Role.SUPER_USER],
        "add_loyalty": [User.Role.SUPER_ADMIN, User.Role.SUPER_USER],
    }

    def get_permissions(self):
        if self.action in {"list", "retrieve", "by_store"}:
            return [AllowAny()]
        return [IsAuthenticated(), AllowedRolesPermission()]
    filterset_fields = ("store", "user__status")
    search_fields = ("user__full_name", "user__email", "user__phone")
    ordering_fields = ("user__full_name", "loyalty_points", "created_at")

    def get_queryset(self):
        return CustomerProfile.objects.select_related("user", "store").all()

    @action(detail=False, methods=["get"], url_path=r"by-store/(?P<store_id>[^/.]+)")
    def by_store(self, request, store_id=None):
        queryset = self.filter_queryset(self.get_queryset().filter(store_id=store_id))
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=["patch"], url_path="add-loyalty")
    def add_loyalty(self, request, pk=None):
        customer = self.get_object()
        serializer = LoyaltySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        customer.loyalty_points += serializer.validated_data["points"]
        customer.save(update_fields=["loyalty_points"])
        return Response(self.get_serializer(customer).data)

    def perform_destroy(self, instance):
        instance.user.status = User.Status.INACTIVE
        instance.user.save(update_fields=["status", "is_active", "is_staff", "is_superuser"])
