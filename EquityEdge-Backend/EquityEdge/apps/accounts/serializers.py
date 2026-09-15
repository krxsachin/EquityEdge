import re
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers
from rest_framework.exceptions import PermissionDenied

from .models import User
from .mongo_auth import is_valid_phone, normalize_phone


ROLE_LABELS = {
    User.Role.SUPER_ADMIN: "super admin",
    User.Role.SUPER_USER: "super user",
    User.Role.AGENT: "agent",
    User.Role.CUSTOMER: "customer",
}
ROLE_INPUTS = {
    "super admin": User.Role.SUPER_ADMIN,
    "super_admin": User.Role.SUPER_ADMIN,
    "super user": User.Role.SUPER_USER,
    "super_user": User.Role.SUPER_USER,
    "agent": User.Role.AGENT,
    "operational agent": User.Role.AGENT,
    "operational_agent": User.Role.AGENT,
    "customer": User.Role.CUSTOMER,
    "retail customer": User.Role.CUSTOMER,
    "retail_customer": User.Role.CUSTOMER,
}

STATUS_LABELS = {
    User.Status.PENDING: "Pending",
    User.Status.APPROVED: "Approved",
    User.Status.REJECTED: "Rejected",
    User.Status.SUSPENDED: "Suspended",
    "active": "Approved",
    "inactive": "Suspended",
}
STATUS_INPUTS = {
    "pending": User.Status.PENDING,
    "Pending": User.Status.PENDING,
    "approved": User.Status.APPROVED,
    "Approved": User.Status.APPROVED,
    "rejected": User.Status.REJECTED,
    "Rejected": User.Status.REJECTED,
    "suspended": User.Status.SUSPENDED,
    "Suspended": User.Status.SUSPENDED,
    "active": User.Status.APPROVED,
    "Active": User.Status.APPROVED,
    "inactive": User.Status.SUSPENDED,
    "Inactive": User.Status.SUSPENDED,
}


def serialize_role(value: str) -> str:
    return ROLE_LABELS.get(value, value)


def parse_role(value: str) -> str:
    if not value:
        return User.Role.CUSTOMER
    cleaned = str(value).strip().lower()
    return ROLE_INPUTS.get(cleaned, value)


def serialize_status(value: str) -> str:
    return STATUS_LABELS.get(value, value)


def parse_status(value: str) -> str:
    return STATUS_INPUTS.get(value, str(value).lower())


def validate_strong_password(value: str) -> None:
    if not value or len(value) < 8:
        raise serializers.ValidationError("Password must be at least 8 characters long.")
    if not re.search(r"[A-Z]", value):
        raise serializers.ValidationError("Password must contain at least one uppercase letter.")
    if not re.search(r"[a-z]", value):
        raise serializers.ValidationError("Password must contain at least one lowercase letter.")
    if not re.search(r"\d", value):
        raise serializers.ValidationError("Password must contain at least one digit.")
    if not re.search(r"[^a-zA-Z0-9\s]", value):
        raise serializers.ValidationError("Password must contain at least one special character.")


class AuthUserSerializer(serializers.ModelSerializer):
    id = serializers.CharField(read_only=True)
    created_at = serializers.DateTimeField(source="date_joined", read_only=True)

    class Meta:
        model = User
        fields = (
            "id",
            "full_name",
            "email",
            "phone",
            "email_verified",
            "phone_verified",
            "store_id",
            "store_name",
            "role",
            "status",
            "is_active",
            "approved_by",
            "approved_at",
            "created_at",
            "date_joined",
            "last_login",
        )
        read_only_fields = fields

    def to_representation(self, instance):
        data = super().to_representation(instance)
        data["name"] = data.get("full_name") or instance.full_name
        data["role"] = serialize_role(instance.role)
        data["status"] = serialize_status(instance.status)
        return data


class LoginSerializer(serializers.Serializer):
    login_identifier = serializers.CharField(required=False, allow_blank=True)
    identifier = serializers.CharField(required=False, allow_blank=True)
    email = serializers.CharField(required=False, allow_blank=True)
    phone = serializers.CharField(required=False, allow_blank=True)
    password = serializers.CharField(style={"input_type": "password"})

    def validate(self, attrs):
        identifier = (
            attrs.get("login_identifier")
            or attrs.get("identifier")
            or attrs.get("email")
            or attrs.get("phone")
        )
        password = attrs.get("password")

        if not identifier or not identifier.strip():
            raise serializers.ValidationError({"identifier": "Email address or phone number is required."})
        if not password:
            raise serializers.ValidationError({"password": "Password is required."})

        attrs["login_identifier"] = identifier.strip()
        return attrs


class LogoutSerializer(serializers.Serializer):
    refresh = serializers.CharField(required=False, allow_blank=True)


class ProfileSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=False, allow_blank=True, style={"input_type": "password"})

    class Meta:
        model = User
        fields = ("full_name", "email", "phone", "password")

    def to_internal_value(self, data):
        data = data.copy()
        if "name" in data and "full_name" not in data:
            data["full_name"] = data["name"]
        if "phone" in data and data["phone"]:
            data["phone"] = normalize_phone(data["phone"])
        return super().to_internal_value(data)

    def to_representation(self, instance):
        data = super().to_representation(instance)
        data["name"] = data["full_name"]
        return data

    def update(self, instance, validated_data):
        password = validated_data.pop("password", "").strip()
        for field, value in validated_data.items():
            setattr(instance, field, value)
        if password:
            validate_strong_password(password)
            instance.set_password(password)
        instance.save()
        return instance


class ChangePasswordSerializer(serializers.Serializer):
    old_password = serializers.CharField(style={"input_type": "password"})
    new_password = serializers.CharField(style={"input_type": "password"})

    def validate_old_password(self, value):
        user = self.context["request"].user
        if not user.check_password(value):
            raise serializers.ValidationError("Current password is incorrect.")
        return value

    def validate_new_password(self, value):
        validate_strong_password(value)
        return value


class UserSerializer(serializers.ModelSerializer):
    id = serializers.CharField(read_only=True)
    password = serializers.CharField(
        write_only=True,
        required=False,
        style={"input_type": "password"},
    )

    created_at = serializers.DateTimeField(source="date_joined", read_only=True)

    class Meta:
        model = User
        fields = (
            "id",
            "full_name",
            "email",
            "phone",
            "password",
            "email_verified",
            "phone_verified",
            "store_id",
            "store_name",
            "role",
            "status",
            "is_active",
            "approved_by",
            "approved_at",
            "created_at",
            "date_joined",
            "last_login",
        )
        read_only_fields = ("id", "date_joined", "created_at", "last_login")

    def to_internal_value(self, data):
        data = data.copy()
        if "name" in data and "full_name" not in data:
            data["full_name"] = data["name"]
        if "role" in data:
            data["role"] = parse_role(data["role"])
        if "status" in data:
            data["status"] = parse_status(data["status"])
        if "phone" in data and data["phone"]:
            data["phone"] = normalize_phone(data["phone"])
        return super().to_internal_value(data)

    def to_representation(self, instance):
        data = super().to_representation(instance)
        data["name"] = data["full_name"]
        data["role"] = serialize_role(instance.role)
        data["status"] = serialize_status(instance.status)
        return data

    def validate(self, attrs):
        if self.instance is None and not attrs.get("password"):
            raise serializers.ValidationError({"password": "Password is required when creating a user."})
        return attrs

    def create(self, validated_data):
        password = validated_data.pop("password")
        validate_strong_password(password)
        return User.objects.create_user(password=password, **validated_data)

    def update(self, instance, validated_data):
        password = validated_data.pop("password", None)
        for field, value in validated_data.items():
            setattr(instance, field, value)
        if password:
            validate_strong_password(password)
            instance.set_password(password)
        instance.save()
        return instance


class RegisterSerializer(serializers.ModelSerializer):
    confirm_password = serializers.CharField(write_only=True, required=False, style={"input_type": "password"})
    password = serializers.CharField(write_only=True, required=True, style={"input_type": "password"})
    store_id = serializers.CharField(required=True, write_only=False)
    store_name = serializers.CharField(required=False, allow_blank=True)

    class Meta:
        model = User
        fields = ("id", "full_name", "email", "phone", "password", "confirm_password", "role", "store_id", "store_name", "email_verified", "phone_verified", "date_joined")
        read_only_fields = ("id", "date_joined", "email_verified", "phone_verified")

    def to_internal_value(self, data):
        data = data.copy()
        if "name" in data and "full_name" not in data:
            data["full_name"] = data["name"]
        if "role" in data:
            data["role"] = parse_role(data["role"])
        if "phone" in data and data["phone"]:
            data["phone"] = normalize_phone(data["phone"])
        return super().to_internal_value(data)

    def validate_role(self, value):
        role_parsed = parse_role(value)
        # Block privileged role self-registration with HTTP 403 Forbidden
        if role_parsed in {User.Role.SUPER_ADMIN, User.Role.SUPER_USER}:
            raise PermissionDenied(
                "Registration for this role is restricted. Super Admin and Super User accounts cannot be self-registered."
            )
        if role_parsed not in {User.Role.AGENT, User.Role.CUSTOMER}:
            raise serializers.ValidationError("Role must be either 'Operational Agent' or 'Retail Customer'.")
        return role_parsed

    def validate_email(self, value):
        if not value:
            raise serializers.ValidationError("Email address is required.")
        email_clean = value.strip().lower()
        if User.objects.filter(email__iexact=email_clean).exists():
            raise serializers.ValidationError("An account with this email address already exists.")
        return email_clean

    def validate_phone(self, value):
        if not value or not str(value).strip():
            raise serializers.ValidationError("Phone number is required.")
        normalized = normalize_phone(value)
        if not is_valid_phone(normalized):
            raise serializers.ValidationError("Please provide a valid phone number (e.g. +919876543210 or 10-15 digits).")
        if User.objects.filter(phone=normalized).exists():
            raise serializers.ValidationError("An account with this phone number already exists.")
        return normalized

    def validate(self, attrs):
        password = attrs.get("password")
        confirm_password = attrs.get("confirm_password")

        validate_strong_password(password)

        if confirm_password is not None and password != confirm_password:
            raise serializers.ValidationError({"confirm_password": "Passwords do not match."})

        # Validate Store Selection
        store_id = attrs.get("store_id")
        if not store_id or not str(store_id).strip():
            raise serializers.ValidationError({"store_id": "Store selection is mandatory. Please select an operational branch store."})

        from apps.store.models import Store
        from bson import ObjectId
        store_clean = str(store_id).strip()
        store_obj = Store.objects.filter(store_id=store_clean).first()
        if not store_obj and ObjectId.is_valid(store_clean):
            try:
                store_obj = Store.objects.filter(id=store_clean).first()
            except Exception:
                store_obj = None
        if not store_obj:
            raise serializers.ValidationError({"store_id": f"Invalid Store ID '{store_id}'. Please select a valid store."})

        attrs["store_id"] = store_obj.store_id
        attrs["store_name"] = store_obj.name

        return attrs

    def create(self, validated_data):
        validated_data.pop("confirm_password", None)
        password = validated_data.pop("password")
        role = validated_data.get("role", User.Role.CUSTOMER)

        # Accounts start unverified and inactive until OTP verification
        validated_data["email_verified"] = False
        validated_data["phone_verified"] = False
        validated_data["is_active"] = False

        if role == User.Role.AGENT:
            validated_data["status"] = User.Status.PENDING
        else:
            validated_data["status"] = User.Status.APPROVED

        return User.objects.create_user(password=password, **validated_data)

    def to_representation(self, instance):
        data = super().to_representation(instance)
        data["role"] = serialize_role(instance.role)
        data["status"] = serialize_status(instance.status)
        return data


class AdminCreateUserSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=True, style={"input_type": "password"})

    class Meta:
        model = User
        fields = ("id", "full_name", "email", "phone", "password", "role", "status", "date_joined")
        read_only_fields = ("id", "date_joined")

    def to_internal_value(self, data):
        data = data.copy()
        if "name" in data and "full_name" not in data:
            data["full_name"] = data["name"]
        if "role" in data:
            data["role"] = parse_role(data["role"])
        if "status" in data:
            data["status"] = parse_status(data["status"])
        if "phone" in data and data["phone"]:
            data["phone"] = normalize_phone(data["phone"])
        return super().to_internal_value(data)

    def validate_email(self, value):
        email_clean = value.strip().lower()
        if User.objects.filter(email__iexact=email_clean).exists():
            raise serializers.ValidationError("An account with this email address already exists.")
        return email_clean

    def validate_phone(self, value):
        if not value:
            return None
        normalized = normalize_phone(value)
        if not is_valid_phone(normalized):
            raise serializers.ValidationError("Invalid phone format.")
        if User.objects.filter(phone=normalized).exists():
            raise serializers.ValidationError("An account with this phone number already exists.")
        return normalized

    def validate(self, attrs):
        password = attrs.get("password")
        validate_strong_password(password)
        return attrs

    def create(self, validated_data):
        password = validated_data.pop("password")
        role = validated_data.get("role", User.Role.CUSTOMER)
        validated_data.setdefault("email_verified", True)
        validated_data.setdefault("phone_verified", True)
        validated_data.setdefault("store_id", "STR-011")
        validated_data.setdefault("store_name", "BKC Wealth Hub, Mumbai")
        if role == User.Role.SUPER_ADMIN:
            return User.objects.create_superuser(password=password, **validated_data)
        return User.objects.create_user(password=password, **validated_data)

    def to_representation(self, instance):
        data = super().to_representation(instance)
        data["role"] = serialize_role(instance.role)
        data["status"] = serialize_status(instance.status)
        return data


class CreateSuperUserSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=True, style={"input_type": "password"})

    class Meta:
        model = User
        fields = ("id", "full_name", "email", "phone", "password", "role", "status", "date_joined")
        read_only_fields = ("id", "date_joined")

    def to_internal_value(self, data):
        data = data.copy()
        if "name" in data and "full_name" not in data:
            data["full_name"] = data["name"]
        if "phone" in data and data["phone"]:
            data["phone"] = normalize_phone(data["phone"])
        return super().to_internal_value(data)

    def validate_email(self, value):
        email_clean = value.strip().lower()
        if User.objects.filter(email__iexact=email_clean).exists():
            raise serializers.ValidationError("An account with this email address already exists.")
        return email_clean

    def validate_phone(self, value):
        if not value:
            return None
        normalized = normalize_phone(value)
        if not is_valid_phone(normalized):
            raise serializers.ValidationError("Invalid phone format.")
        if User.objects.filter(phone=normalized).exists():
            raise serializers.ValidationError("An account with this phone number already exists.")
        return normalized

    def validate(self, attrs):
        password = attrs.get("password")
        validate_strong_password(password)
        return attrs

    def create(self, validated_data):
        password = validated_data.pop("password")
        validated_data["role"] = User.Role.SUPER_USER
        validated_data["status"] = User.Status.APPROVED
        validated_data["is_active"] = True
        validated_data["email_verified"] = True
        validated_data["phone_verified"] = True
        validated_data.setdefault("store_id", "STR-011")
        validated_data.setdefault("store_name", "BKC Wealth Hub, Mumbai")
        return User.objects.create_user(password=password, **validated_data)

    def to_representation(self, instance):
        data = super().to_representation(instance)
        data["role"] = serialize_role(instance.role)
        data["status"] = serialize_status(instance.status)
        return data


class UserStatusUpdateSerializer(serializers.Serializer):
    status = serializers.CharField(required=True)

    def validate_status(self, value):
        parsed = parse_status(value)
        if parsed not in {User.Status.PENDING, User.Status.APPROVED, User.Status.REJECTED, User.Status.SUSPENDED}:
            raise serializers.ValidationError(
                "Status must be one of: 'pending', 'approved', 'rejected', 'suspended'."
            )
        return parsed


class VerifyOtpSerializer(serializers.Serializer):
    user_id = serializers.CharField(required=False)
    email = serializers.CharField(required=False)
    otp = serializers.CharField(required=False)
    code = serializers.CharField(required=False)

    def validate(self, attrs):
        user_id = attrs.get("user_id")
        email = attrs.get("email")
        if not user_id and email:
            user = User.objects.filter(email__iexact=str(email).strip()).first()
            if user:
                attrs["user_id"] = str(user.id)
        if not attrs.get("user_id"):
            raise serializers.ValidationError({"user_id": "user_id or email is required."})
        otp = attrs.get("otp") or attrs.get("code")
        if not otp:
            raise serializers.ValidationError({"otp": "otp or code is required."})
        val = str(otp).strip()
        if not val.isdigit() or len(val) != 6:
            raise serializers.ValidationError({"otp": "OTP must be exactly 6 numeric digits."})
        attrs["otp"] = val
        return attrs


class ResendOtpSerializer(serializers.Serializer):
    user_id = serializers.CharField(required=False)
    email = serializers.CharField(required=False)
    channel = serializers.ChoiceField(choices=["email", "phone"], required=False, default="email")

    def validate(self, attrs):
        user_id = attrs.get("user_id")
        email = attrs.get("email")
        if not user_id and email:
            user = User.objects.filter(email__iexact=str(email).strip()).first()
            if user:
                attrs["user_id"] = str(user.id)
        if not attrs.get("user_id"):
            raise serializers.ValidationError({"user_id": "user_id or email is required."})
        return attrs

