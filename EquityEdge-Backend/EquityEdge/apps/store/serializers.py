from django.contrib.auth.password_validation import validate_password
from django.db import transaction
from rest_framework import serializers

from apps.accounts.models import User
from apps.accounts.serializers import parse_status, serialize_role, serialize_status

from .models import CustomerProfile, Store


class StoreSerializer(serializers.ModelSerializer):
    id = serializers.CharField(read_only=True)
    manager_name = serializers.CharField(source="manager.full_name", read_only=True)
    manager = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.exclude(role=User.Role.CUSTOMER),
        required=False,
        allow_null=True,
        pk_field=serializers.CharField(),
    )
    store_id = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    owner = serializers.CharField(required=False, allow_blank=True)
    email = serializers.EmailField(required=False, allow_blank=True, allow_null=True)
    phone = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    address = serializers.CharField(required=False, allow_blank=True)

    class Meta:
        model = Store
        fields = (
            "id",
            "store_id",
            "name",
            "owner",
            "email",
            "phone",
            "location",
            "address",
            "manager",
            "manager_name",
            "status",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "manager_name", "created_at", "updated_at")

    def to_internal_value(self, data):
        data = data.copy()
        if "status" in data and data["status"]:
            s = str(data["status"]).strip().lower()
            if s == "active":
                data["status"] = Store.Status.ACTIVE
            elif s == "maintenance":
                data["status"] = Store.Status.MAINTENANCE
            elif s == "inactive":
                data["status"] = Store.Status.INACTIVE
            else:
                data["status"] = Store.Status.ACTIVE

        # Synchronize location and address if one is omitted
        if "location" in data and not data.get("address"):
            data["address"] = data["location"]
        elif "address" in data and not data.get("location"):
            data["location"] = data["address"]

        return super().to_internal_value(data)

    def validate_name(self, value):
        if not value or not str(value).strip():
            raise serializers.ValidationError("Store name is required.")
        name_clean = value.strip()
        qs = Store.objects.filter(name__iexact=name_clean)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError("A store with this name already exists.")
        return name_clean

    def validate_store_id(self, value):
        if value and str(value).strip():
            sid_clean = str(value).strip().upper()
            qs = Store.objects.filter(store_id__iexact=sid_clean)
            if self.instance:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                raise serializers.ValidationError("A store with this Store ID already exists.")
            return sid_clean
        return value

    def to_representation(self, instance):
        data = super().to_representation(instance)
        data["manager_id"] = str(instance.manager_id) if instance.manager_id else None
        manager_label = instance.manager.full_name if instance.manager else (instance.owner or "Branch Manager")
        data["manager"] = manager_label
        data["owner"] = instance.owner or manager_label
        data["store_id"] = instance.store_id or f"STR-{str(instance.id)[-3:].upper()}"
        data["address"] = instance.address or instance.location
        data["status"] = instance.status
        data["created_at"] = instance.created_at.isoformat() if instance.created_at else None
        data["updated_at"] = instance.updated_at.isoformat() if instance.updated_at else None
        return data


class CustomerProfileSerializer(serializers.ModelSerializer):
    id = serializers.CharField(read_only=True)
    user_id = serializers.CharField(source="user.id", read_only=True)
    full_name = serializers.CharField(source="user.full_name")
    email = serializers.EmailField(source="user.email")
    phone = serializers.CharField(source="user.phone", required=False, allow_blank=True)
    status = serializers.ChoiceField(source="user.status", choices=User.Status.choices, required=False)
    password = serializers.CharField(write_only=True, required=False, style={"input_type": "password"})
    store = serializers.PrimaryKeyRelatedField(queryset=Store.objects.all(), required=False, allow_null=True, pk_field=serializers.CharField())
    store_name = serializers.CharField(source="store.name", read_only=True)
    date_joined = serializers.DateTimeField(source="user.date_joined", read_only=True)

    class Meta:
        model = CustomerProfile
        fields = (
            "id",
            "user_id",
            "full_name",
            "email",
            "phone",
            "password",
            "status",
            "store",
            "store_name",
            "address",
            "loyalty_points",
            "date_joined",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "user_id", "store_name", "date_joined", "created_at", "updated_at")

    def to_internal_value(self, data):
        data = data.copy()
        if "name" in data and "full_name" not in data:
            data["full_name"] = data["name"]
        if "status" in data:
            data["status"] = parse_status(data["status"])
        return super().to_internal_value(data)

    def to_representation(self, instance):
        data = super().to_representation(instance)
        data["name"] = data["full_name"]
        data["role"] = serialize_role(User.Role.CUSTOMER)
        data["status"] = serialize_status(instance.user.status)
        return data

    def validate(self, attrs):
        if self.instance is None and not attrs.get("password"):
            raise serializers.ValidationError({"password": "Password is required when creating a customer."})
        return attrs

    def validate_email(self, value):
        queryset = User.objects.filter(email__iexact=value)
        if self.instance:
            queryset = queryset.exclude(pk=self.instance.user_id)
        if queryset.exists():
            raise serializers.ValidationError("A user with this email already exists.")
        return value

    @transaction.atomic
    def create(self, validated_data):
        user_data = validated_data.pop("user")
        password = validated_data.pop("password")
        validate_password(password)
        user = User.objects.create_user(
            email=user_data["email"],
            password=password,
            full_name=user_data["full_name"],
            phone=user_data.get("phone", ""),
            role=User.Role.CUSTOMER,
            status=user_data.get("status", User.Status.ACTIVE),
        )
        return CustomerProfile.objects.create(user=user, **validated_data)

    @transaction.atomic
    def update(self, instance, validated_data):
        user_data = validated_data.pop("user", {})
        password = validated_data.pop("password", None)
        user = instance.user

        for field, value in user_data.items():
            setattr(user, field, value)

        user.role = User.Role.CUSTOMER
        if password:
            validate_password(password, user)
            user.set_password(password)
        user.save()

        for field, value in validated_data.items():
            setattr(instance, field, value)
        instance.save()
        return instance


class LoyaltySerializer(serializers.Serializer):
    points = serializers.IntegerField(min_value=1)
