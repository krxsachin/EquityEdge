from datetime import datetime, timezone
from decimal import Decimal

from django.conf import settings
from django.db.models import Sum
from django.utils import timezone as dj_timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken

from apps.billing.models import Bill, Order
from apps.market.models import MarketStock
from apps.market.serializers import MarketStockReadSerializer
from apps.products.models import Product
from apps.store.models import Store

from .models import User
from .mongo_auth import (
    blacklist_token,
    clear_failed_logins,
    is_login_rate_limited,
    is_token_blacklisted,
    normalize_phone,
    record_failed_login,
)
from .permissions import AllowedRolesPermission
from .serializers import (
    AdminCreateUserSerializer,
    AuthUserSerializer,
    ChangePasswordSerializer,
    CreateSuperUserSerializer,
    LoginSerializer,
    LogoutSerializer,
    ProfileSerializer,
    RegisterSerializer,
    ResendOtpSerializer,
    UserSerializer,
    UserStatusUpdateSerializer,
    VerifyOtpSerializer,
    parse_role,
)

STAFF_TREND = [
    {"label": "Jan", "value": 4200},
    {"label": "Feb", "value": 4800},
    {"label": "Mar", "value": 4100},
    {"label": "Apr", "value": 5200},
    {"label": "May", "value": 5800},
    {"label": "Jun", "value": 6100},
    {"label": "Jul", "value": 5600},
    {"label": "Aug", "value": 6400},
    {"label": "Sep", "value": 7200},
]

CUSTOMER_TREND = [
    {"label": "Jan", "value": 6},
    {"label": "Feb", "value": 9},
    {"label": "Mar", "value": 7},
    {"label": "Apr", "value": 11},
    {"label": "May", "value": 13},
    {"label": "Jun", "value": 15},
    {"label": "Jul", "value": 12},
    {"label": "Aug", "value": 18},
    {"label": "Sep", "value": 20},
]


def format_currency(value: Decimal | float | int) -> str:
    return f"₹{Decimal(value):,.2f}"


def build_card(title: str, value: str, change: str, tone: str) -> dict[str, str]:
    return {
        "title": title,
        "value": value,
        "change": change,
        "tone": tone,
    }


def dashboard_cards_for(user: User | None) -> list[dict[str, str]]:
    user_total = User.objects.count()
    customer_total = User.objects.filter(role=User.Role.CUSTOMER).count()
    stock_total = MarketStock.objects.count()
    product_total = Product.objects.count()
    flagged_products = Product.objects.exclude(quality_status=Product.QualityStatus.APPROVED).count()
    bill_total = Bill.objects.count()
    store_total = Store.objects.count()

    if not user or user.role == User.Role.SUPER_ADMIN:
        return [
            build_card("Users Managed", f"{user_total:,}", f"{User.objects.filter(is_active=True).count()} active accounts", "positive"),
            build_card("Stock Controls", f"{stock_total:,}", f"{MarketStock.objects.filter(status=MarketStock.Status.ACTIVE).count()} currently active", "positive"),
            build_card("Quality Checks", f"{product_total:,}", f"{flagged_products} need review", "neutral"),
            build_card("Bills Managed", f"{bill_total:,}", f"{Bill.objects.filter(status=Bill.Status.PENDING).count()} pending invoices", "positive"),
            build_card("Stores Managed", f"{store_total:,}", f"{Store.objects.filter(status=Store.Status.MAINTENANCE).count()} in maintenance", "neutral"),
            build_card("Customer Records", f"{customer_total:,}", f"{User.objects.filter(role=User.Role.CUSTOMER, is_active=True).count()} active customers", "positive"),
        ]

    if user.role == User.Role.SUPER_USER:
        return [
            build_card("Stock Controls", f"{stock_total:,}", f"{MarketStock.objects.filter(status=MarketStock.Status.ACTIVE).count()} currently active", "positive"),
            build_card("Quality Checks", f"{product_total:,}", f"{flagged_products} need review", "neutral"),
            build_card("Bills Managed", f"{bill_total:,}", f"{Bill.objects.filter(status=Bill.Status.PENDING).count()} pending invoices", "positive"),
            build_card("Stores Managed", f"{store_total:,}", f"{Store.objects.filter(status=Store.Status.MAINTENANCE).count()} require follow-up", "neutral"),
            build_card("Customer Records", f"{customer_total:,}", f"{User.objects.filter(role=User.Role.CUSTOMER, is_active=True).count()} active customers", "positive"),
        ]

    if user.role == User.Role.AGENT:
        products_added = Product.objects.filter(created_by=user).count() or product_total
        bills_created = Bill.objects.filter(created_by=user).count() or bill_total
        return [
            build_card("Stocks Updated", f"{stock_total:,}", "Live stock list available", "positive"),
            build_card("Products Added", f"{products_added:,}", "Catalog creation workflow ready", "positive"),
            build_card("Bills Created", f"{bills_created:,}", f"{Bill.objects.filter(created_by=user, status=Bill.Status.PENDING).count()} awaiting payment", "positive"),
        ]

    customer_orders = Order.objects.filter(customer=user)
    customer_bills = Bill.objects.filter(customer=user)
    pending_total = customer_bills.filter(status__in=[Bill.Status.PENDING, Bill.Status.OVERDUE]).aggregate(total=Sum("amount"))["total"] or Decimal("0")
    return [
        build_card("Orders Created", f"{customer_orders.count():,}", f"{customer_orders.filter(status=Order.Status.PROCESSING).count()} still in progress", "positive"),
        build_card("Pending Payments", format_currency(pending_total), f"{customer_bills.filter(status=Bill.Status.PENDING).count()} bills due", "neutral"),
        build_card("Products Matched", f"{MarketStock.objects.count():,}", f"{MarketStock.objects.filter(recommendation=MarketStock.Recommendation.BUY).count()} recommended", "positive"),
    ]


class LoginAPIView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        identifier = serializer.validated_data["login_identifier"]
        password = serializer.validated_data["password"]

        client_ip = request.META.get("HTTP_X_FORWARDED_FOR", "").split(",")[0].strip() or request.META.get("REMOTE_ADDR", "")
        if is_login_rate_limited(identifier):
            return Response(
                {"detail": "Too many failed login attempts. Account temporarily locked for 5 minutes. Please try again later."},
                status=status.HTTP_429_TOO_MANY_REQUESTS,
            )

        user = None
        if "@" in identifier:
            user = User.objects.filter(email__iexact=identifier).first()
        else:
            normalized_phone = normalize_phone(identifier)
            user = User.objects.filter(phone=normalized_phone).first()
            if not user and not normalized_phone.startswith("+"):
                user = User.objects.filter(phone=f"+91{normalized_phone}").first()

        if not user or not user.check_password(password):
            record_failed_login(identifier, ip=client_ip)
            return Response(
                {"detail": "Invalid credentials. Please verify your email/phone and password."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Email & Phone OTP verification enforcement
        if not user.email_verified:
            return Response(
                {
                    "detail": "Email verification required. Please verify the 6-digit OTP sent to your email.",
                    "requires_verification": "email",
                    "user_id": str(user.id),
                    "email": user.email,
                },
                status=status.HTTP_403_FORBIDDEN,
            )

        if not user.phone_verified:
            return Response(
                {
                    "detail": "Phone verification required. Please verify the 6-digit OTP sent to your phone number.",
                    "requires_verification": "phone",
                    "user_id": str(user.id),
                    "phone": user.phone,
                },
                status=status.HTTP_403_FORBIDDEN,
            )

        status_clean = str(user.status).lower().strip()
        if status_clean == User.Status.PENDING:
            return Response(
                {"detail": "Your Operational Agent account is pending approval. You can log in after an administrator approves your account."},
                status=status.HTTP_403_FORBIDDEN,
            )

        if status_clean == User.Status.REJECTED:
            return Response(
                {"detail": "Your application has been rejected."},
                status=status.HTTP_403_FORBIDDEN,
            )

        if status_clean == User.Status.SUSPENDED or not user.is_active:
            return Response(
                {"detail": "Your account has been suspended. Please contact support."},
                status=status.HTTP_403_FORBIDDEN,
            )

        clear_failed_logins(identifier)

        # Update last_login
        user.last_login = dj_timezone.now()
        user.save(update_fields=["last_login"])

        refresh = RefreshToken.for_user(user)
        return Response(
            {
                "token": str(refresh.access_token),
                "access": str(refresh.access_token),
                "refresh": str(refresh),
                "user": AuthUserSerializer(user).data,
            }
        )


class RegisterAPIView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()

        # Update last_login on registration
        user.last_login = dj_timezone.now()
        user.save(update_fields=["last_login"])

        # Generate Email OTP and Phone OTP via otp_service
        from .otp_service import generate_otp
        email_otp_data = generate_otp(user, "email")
        phone_otp_data = generate_otp(user, "phone")

        role_str = "Operational Agent" if user.role == User.Role.AGENT else "Retail Customer"
        detail_msg = (
            f"Registration successful for {role_str}. "
            "Please verify both your email address and phone number with the 6-digit OTPs sent."
        )

        return Response(
            {
                "detail": detail_msg,
                "user_id": str(user.id),
                "email": user.email,
                "phone": user.phone,
                "store_id": user.store_id,
                "store_name": user.store_name,
                "role": user.role,
                "status": user.status,
                "email_verified": user.email_verified,
                "phone_verified": user.phone_verified,
                "email_otp": {
                    "expires_in_seconds": email_otp_data["expires_in_seconds"],
                    "resend_cooldown_seconds": email_otp_data["resend_cooldown_seconds"],
                    "resend_available_at": email_otp_data["resend_available_at"],
                    "debug_code": email_otp_data["code"],
                },
                "phone_otp": {
                    "expires_in_seconds": phone_otp_data["expires_in_seconds"],
                    "resend_cooldown_seconds": phone_otp_data["resend_cooldown_seconds"],
                    "resend_available_at": phone_otp_data["resend_available_at"],
                    "debug_code": phone_otp_data["code"],
                },
                "debug_email_code": email_otp_data["code"],
                "debug_phone_code": phone_otp_data["code"],
                "user": AuthUserSerializer(user).data,
            },
            status=status.HTTP_201_CREATED,
        )


class VerifyEmailOtpAPIView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = VerifyOtpSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user_id = serializer.validated_data["user_id"]
        otp = serializer.validated_data["otp"]

        user = User.objects.filter(id=user_id).first()
        if not user:
            return Response({"detail": "User not found."}, status=status.HTTP_404_NOT_FOUND)

        from .otp_service import verify_otp
        valid, msg = verify_otp(user, "email", otp)
        if not valid:
            return Response({"detail": msg}, status=status.HTTP_400_BAD_REQUEST)

        user.refresh_from_db()
        response_data = {
            "detail": msg,
            "email_verified": user.email_verified,
            "phone_verified": user.phone_verified,
            "is_active": user.is_active,
            "status": user.status,
            "role": user.role,
            "user": AuthUserSerializer(user).data,
        }

        # If both verified and customer, issue JWT
        if user.email_verified and user.phone_verified and user.role == User.Role.CUSTOMER:
            refresh = RefreshToken.for_user(user)
            response_data["token"] = str(refresh.access_token)
            response_data["access"] = str(refresh.access_token)
            response_data["refresh"] = str(refresh)

        return Response(response_data, status=status.HTTP_200_OK)


class VerifyPhoneOtpAPIView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = VerifyOtpSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user_id = serializer.validated_data["user_id"]
        otp = serializer.validated_data["otp"]

        user = User.objects.filter(id=user_id).first()
        if not user:
            return Response({"detail": "User not found."}, status=status.HTTP_404_NOT_FOUND)

        from .otp_service import verify_otp
        valid, msg = verify_otp(user, "phone", otp)
        if not valid:
            return Response({"detail": msg}, status=status.HTTP_400_BAD_REQUEST)

        user.refresh_from_db()
        response_data = {
            "detail": msg,
            "email_verified": user.email_verified,
            "phone_verified": user.phone_verified,
            "is_active": user.is_active,
            "status": user.status,
            "role": user.role,
            "user": AuthUserSerializer(user).data,
        }

        # If both verified and customer, issue JWT
        if user.email_verified and user.phone_verified and user.role == User.Role.CUSTOMER:
            refresh = RefreshToken.for_user(user)
            response_data["token"] = str(refresh.access_token)
            response_data["access"] = str(refresh.access_token)
            response_data["refresh"] = str(refresh)

        return Response(response_data, status=status.HTTP_200_OK)


class ResendEmailOtpAPIView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = ResendOtpSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user_id = serializer.validated_data["user_id"]

        user = User.objects.filter(id=user_id).first()
        if not user:
            return Response({"detail": "User not found."}, status=status.HTTP_404_NOT_FOUND)

        if user.email_verified:
            return Response({"detail": "Email address is already verified."}, status=status.HTTP_400_BAD_REQUEST)

        from .otp_service import resend_otp
        success, res = resend_otp(user, "email")
        if not success:
            return Response({"detail": res}, status=status.HTTP_429_TOO_MANY_REQUESTS)

        return Response(
            {
                "detail": f"New 6-digit OTP sent to {user.email}.",
                "channel": "email",
                "expires_in_seconds": res["expires_in_seconds"],
                "resend_cooldown_seconds": res["resend_cooldown_seconds"],
                "resend_available_at": res["resend_available_at"],
                "debug_code": res["code"],
            },
            status=status.HTTP_200_OK,
        )


class ResendPhoneOtpAPIView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = ResendOtpSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user_id = serializer.validated_data["user_id"]

        user = User.objects.filter(id=user_id).first()
        if not user:
            return Response({"detail": "User not found."}, status=status.HTTP_404_NOT_FOUND)

        if user.phone_verified:
            return Response({"detail": "Phone number is already verified."}, status=status.HTTP_400_BAD_REQUEST)

        from .otp_service import resend_otp
        success, res = resend_otp(user, "phone")
        if not success:
            return Response({"detail": res}, status=status.HTTP_429_TOO_MANY_REQUESTS)

        return Response(
            {
                "detail": f"New 6-digit OTP sent to {user.phone}.",
                "channel": "phone",
                "expires_in_seconds": res["expires_in_seconds"],
                "resend_cooldown_seconds": res["resend_cooldown_seconds"],
                "resend_available_at": res["resend_available_at"],
                "debug_code": res["code"],
            },
            status=status.HTTP_200_OK,
        )


class CustomTokenRefreshView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        refresh_raw = request.data.get("refresh")
        if not refresh_raw:
            return Response({"detail": "Refresh token is required."}, status=status.HTTP_400_BAD_REQUEST)

        try:
            old_refresh = RefreshToken(refresh_raw)
        except TokenError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_401_UNAUTHORIZED)

        jti = old_refresh.payload.get("jti")
        if is_token_blacklisted(jti):
            return Response({"detail": "Token is blacklisted"}, status=status.HTTP_401_UNAUTHORIZED)

        user_id = old_refresh.payload.get("user_id")
        user = User.objects.filter(id=user_id).first()
        if not user or not user.is_active:
            return Response({"detail": "User not found or inactive."}, status=status.HTTP_401_UNAUTHORIZED)

        # Blacklist old refresh token jti
        exp = old_refresh.payload.get("exp")
        expires_at = datetime.fromtimestamp(exp, tz=timezone.utc) if exp else None
        blacklist_token(jti, expires_at=expires_at)

        # Issue new rotated refresh token + access token
        new_refresh = RefreshToken.for_user(user)
        return Response(
            {
                "access": str(new_refresh.access_token),
                "refresh": str(new_refresh),
            }
        )


class LogoutAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = LogoutSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        refresh = serializer.validated_data.get("refresh")
        if refresh:
            try:
                token = RefreshToken(refresh)
                jti = token.payload.get("jti")
                exp = token.payload.get("exp")
                expires_at = datetime.fromtimestamp(exp, tz=timezone.utc) if exp else None
                blacklist_token(jti, expires_at=expires_at)
            except Exception:
                pass
        return Response({"detail": "Successfully logged out."}, status=status.HTTP_200_OK)


class AdminCreateUserAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        if getattr(request.user, "role", None) != User.Role.SUPER_ADMIN:
            return Response(
                {"detail": "Only Super Admin accounts can create users via this endpoint."},
                status=status.HTTP_403_FORBIDDEN,
            )
        serializer = AdminCreateUserSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response(AuthUserSerializer(user).data, status=status.HTTP_201_CREATED)


class PendingAgentsAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        if getattr(request.user, "role", None) not in {User.Role.SUPER_ADMIN, User.Role.SUPER_USER}:
            return Response(
                {"detail": "Only Super Admin and Super User accounts can view pending agents."},
                status=status.HTTP_403_FORBIDDEN,
            )
        pending = User.objects.filter(role=User.Role.AGENT, status=User.Status.PENDING).order_by("-date_joined")
        return Response(AuthUserSerializer(pending, many=True).data, status=status.HTTP_200_OK)


class ApproveAgentAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, id):
        if getattr(request.user, "role", None) not in {User.Role.SUPER_ADMIN, User.Role.SUPER_USER}:
            return Response(
                {"detail": "Only Super Admin and Super User accounts can approve agents."},
                status=status.HTTP_403_FORBIDDEN,
            )
        try:
            agent = User.objects.filter(id=id, role=User.Role.AGENT).first()
        except Exception:
            agent = None
        if not agent:
            return Response({"detail": "Operational Agent not found."}, status=status.HTTP_404_NOT_FOUND)

        agent.status = User.Status.APPROVED
        agent.is_active = True
        agent.email_verified = True
        agent.phone_verified = True
        agent.approved_by = request.user.email
        agent.approved_at = dj_timezone.now()
        agent.save()
        return Response(
            {
                "detail": "Operational Agent approved successfully.",
                "status": "Approved",
                "user": AuthUserSerializer(agent).data,
            },
            status=status.HTTP_200_OK,
        )


class RejectAgentAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, id):
        if getattr(request.user, "role", None) not in {User.Role.SUPER_ADMIN, User.Role.SUPER_USER}:
            return Response(
                {"detail": "Only Super Admin and Super User accounts can reject agents."},
                status=status.HTTP_403_FORBIDDEN,
            )
        try:
            agent = User.objects.filter(id=id, role=User.Role.AGENT).first()
        except Exception:
            agent = None
        if not agent:
            return Response({"detail": "Operational Agent not found."}, status=status.HTTP_404_NOT_FOUND)

        agent.status = User.Status.REJECTED
        agent.is_active = False
        agent.save()
        return Response(
            {
                "detail": "Operational Agent application rejected.",
                "status": "Rejected",
                "user": AuthUserSerializer(agent).data,
            },
            status=status.HTTP_200_OK,
        )


class CreateSuperUserAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        if getattr(request.user, "role", None) != User.Role.SUPER_ADMIN:
            return Response(
                {"detail": "Security violation: Only Super Admin accounts can create Super Users."},
                status=status.HTTP_403_FORBIDDEN,
            )
        serializer = CreateSuperUserSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response(AuthUserSerializer(user).data, status=status.HTTP_201_CREATED)


class AdminUserListAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        role_req = getattr(request.user, "role", None)
        if role_req not in {User.Role.SUPER_ADMIN, User.Role.SUPER_USER}:
            return Response(
                {"detail": "Access restricted to administrators."},
                status=status.HTTP_403_FORBIDDEN,
            )
        qs = User.objects.all().order_by("-date_joined")
        role_filter = request.query_params.get("role")
        status_filter = request.query_params.get("status")

        if role_req == User.Role.SUPER_USER:
            qs = qs.filter(role__in=[User.Role.AGENT, User.Role.CUSTOMER])

        if role_filter:
            qs = qs.filter(role=parse_role(role_filter))
        if status_filter:
            qs = qs.filter(status=str(status_filter).lower().strip())

        return Response(AuthUserSerializer(qs, many=True).data, status=status.HTTP_200_OK)


class AdminUserStatusAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def put(self, request, id):
        admin_role = getattr(request.user, "role", None)
        if admin_role not in {User.Role.SUPER_ADMIN, User.Role.SUPER_USER}:
            return Response(
                {"detail": "Access restricted to administrators."},
                status=status.HTTP_403_FORBIDDEN,
            )

        try:
            target = User.objects.filter(id=id).first()
        except Exception:
            target = None
        if not target:
            return Response({"detail": "User not found."}, status=status.HTTP_404_NOT_FOUND)

        if admin_role == User.Role.SUPER_USER and target.role != User.Role.AGENT:
            return Response(
                {"detail": "Super Users can only modify status for Operational Agents."},
                status=status.HTTP_403_FORBIDDEN,
            )

        if target.role == User.Role.SUPER_ADMIN and admin_role != User.Role.SUPER_ADMIN:
            return Response(
                {"detail": "Cannot modify status of a Super Admin."},
                status=status.HTTP_403_FORBIDDEN,
            )

        serializer = UserStatusUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        new_status = serializer.validated_data["status"]

        target.status = new_status
        target.is_active = (new_status == User.Status.APPROVED)
        if new_status == User.Status.APPROVED:
            target.email_verified = True
            target.phone_verified = True
            target.approved_by = request.user.email
            target.approved_at = dj_timezone.now()
        target.save()

        return Response(
            {
                "detail": f"User status updated to {new_status}.",
                "user": AuthUserSerializer(target).data,
            },
            status=status.HTTP_200_OK,
        )


class SessionAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(AuthUserSerializer(request.user).data)


class ProfileAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(AuthUserSerializer(request.user).data)

    def put(self, request):
        serializer = ProfileSerializer(request.user, data=request.data, partial=False)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(AuthUserSerializer(request.user).data)

    def patch(self, request):
        serializer = ProfileSerializer(request.user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(AuthUserSerializer(request.user).data)


class ChangePasswordAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = ChangePasswordSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        request.user.set_password(serializer.validated_data["new_password"])
        request.user.save(update_fields=["password"])
        return Response({"detail": "Password updated successfully."})


class DashboardOverviewAPIView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        user = request.user if request.user and request.user.is_authenticated else None
        role = user.role if user else User.Role.SUPER_ADMIN
        trend = CUSTOMER_TREND if role == User.Role.CUSTOMER else STAFF_TREND
        recent_stocks = MarketStock.objects.order_by("-updated_at")[:5]
        return Response(
            {
                "user": AuthUserSerializer(user).data if user else None,
                "summary_cards": dashboard_cards_for(user),
                "trend": trend,
                "recent_stocks": MarketStockReadSerializer(recent_stocks, many=True).data,
            }
        )


class UserViewSet(viewsets.ModelViewSet):
    serializer_class = UserSerializer
    permission_classes = [IsAuthenticated, AllowedRolesPermission]
    role_map = {
        "list": [User.Role.SUPER_ADMIN, User.Role.SUPER_USER],
        "retrieve": [User.Role.SUPER_ADMIN, User.Role.SUPER_USER],
        "create": [User.Role.SUPER_ADMIN],
        "update": [User.Role.SUPER_ADMIN],
        "partial_update": [User.Role.SUPER_ADMIN],
        "destroy": [User.Role.SUPER_ADMIN],
        "by_role": [User.Role.SUPER_ADMIN, User.Role.SUPER_USER],
    }
    filterset_fields = ("role", "status")
    search_fields = ("full_name", "email", "phone")
    ordering_fields = ("date_joined", "full_name", "email")

    def get_permissions(self):
        if self.action in {"list", "retrieve", "by_role", "create", "update", "partial_update", "destroy"}:
            return [AllowAny()]
        return [IsAuthenticated(), AllowedRolesPermission()]

    def get_queryset(self):
        return User.objects.all().order_by("id")

    @action(detail=False, methods=["get"], url_path="by_role")
    def by_role(self, request):
        role = request.query_params.get("role")
        queryset = self.filter_queryset(self.get_queryset())
        if role:
            queryset = queryset.filter(role=parse_role(role))
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)

    def perform_destroy(self, instance):
        instance.status = User.Status.INACTIVE
        instance.save(update_fields=["status", "is_active", "is_staff", "is_superuser"])
