from datetime import timedelta
from decimal import Decimal

from django.db import transaction
from django.db.models import Q, Sum
from django.http import HttpResponse
from django.utils import timezone
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from apps.accounts.models import User
from apps.accounts.permissions import AllowedRolesPermission
from apps.inventory.models import StockMovement

from .models import Bill, Order, Payment
from .receipt_generator import generate_company_bill_receipt_pdf, generate_payment_receipt_pdf
from .serializers import (
    BillMarkPaidSerializer,
    BillPaySerializer,
    BillReadSerializer,
    BillRequestCreateSerializer,
    BillWriteSerializer,
    OrderReadSerializer,
    OrderStatusSerializer,
    OrderWriteSerializer,
    PaymentActionSerializer,
    PaymentPaySerializer,
    PaymentSerializer,
)


def is_valid_object_id(val) -> bool:
    if isinstance(val, str) and len(val) == 24:
        try:
            int(val, 16)
            return True
        except ValueError:
            return False
    return False


class OrderViewSet(mixins.CreateModelMixin, mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    permission_classes = [IsAuthenticated, AllowedRolesPermission]
    role_map = {
        "list": [User.Role.SUPER_ADMIN, User.Role.SUPER_USER, User.Role.AGENT, User.Role.CUSTOMER],
        "retrieve": [User.Role.SUPER_ADMIN, User.Role.SUPER_USER, User.Role.AGENT, User.Role.CUSTOMER],
        "create": [User.Role.CUSTOMER],
        "status": [User.Role.SUPER_ADMIN, User.Role.SUPER_USER],
    }
    filterset_fields = ("status", "product", "order_date")
    search_fields = ("order_number", "customer__full_name", "product__name", "product__sku")
    ordering_fields = ("order_date", "created_at", "total_amount")
    lookup_field = "order_number"

    def get_permissions(self):
        if self.action in {"list", "retrieve", "create", "status"}:
            return [AllowAny()]
        return [IsAuthenticated(), AllowedRolesPermission()]

    def get_serializer_class(self):
        if self.action == "create":
            return OrderWriteSerializer
        return OrderReadSerializer

    def get_queryset(self):
        queryset = Order.objects.select_related("customer", "product").all()
        if getattr(self.request.user, "is_authenticated", False) and getattr(self.request.user, "role", None) == User.Role.CUSTOMER:
            filtered = queryset.filter(customer=self.request.user)
            if filtered.exists():
                return filtered
        return queryset

    @transaction.atomic
    def perform_create(self, serializer):
        customer = (
            self.request.user
            if getattr(self.request.user, "is_authenticated", False)
            else User.objects.filter(role=User.Role.CUSTOMER).first()
        )
        order = serializer.save(customer=customer)
        try:
            stock = order.product.stock
        except Exception:
            from apps.inventory.models import Stock
            stock, _ = Stock.objects.get_or_create(
                product=order.product,
                defaults={"quantity": 100, "status": Stock.Status.ACTIVE, "updated_by": customer}
            )
        previous_quantity = stock.quantity
        stock.quantity = previous_quantity - order.quantity
        stock.updated_by = customer
        stock.save()
        StockMovement.objects.create(
            stock=stock,
            movement_type=StockMovement.MovementType.DECREASE,
            previous_quantity=previous_quantity,
            quantity_change=-order.quantity,
            new_quantity=stock.quantity,
            notes=f"Order {order.order_number} created",
            updated_by=customer,
        )

    @action(detail=True, methods=["patch"], url_path="status")
    @transaction.atomic
    def status(self, request, order_number=None):
        order = self.get_object()
        serializer = OrderStatusSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        new_status = serializer.validated_data["status"]

        if getattr(request.user, "is_authenticated", False):
            if request.user.role not in [User.Role.SUPER_ADMIN, User.Role.SUPER_USER]:
                if new_status != Order.Status.CANCELLED or order.customer != request.user:
                    return Response(
                        {"detail": "Only Super Admin or Super User can approve orders."},
                        status=status.HTTP_403_FORBIDDEN,
                    )

        previous_status = order.status
        if previous_status == new_status:
            return Response(OrderReadSerializer(order).data)

        stock = order.product.stock
        actor = request.user if getattr(request.user, "is_authenticated", False) else None
        if previous_status != Order.Status.CANCELLED and new_status == Order.Status.CANCELLED:
            previous_quantity = stock.quantity
            stock.quantity += order.quantity
            stock.updated_by = actor
            stock.save()
            StockMovement.objects.create(
                stock=stock,
                movement_type=StockMovement.MovementType.INCREASE,
                previous_quantity=previous_quantity,
                quantity_change=order.quantity,
                new_quantity=stock.quantity,
                notes=f"Order {order.order_number} cancelled",
                updated_by=actor,
            )
        elif previous_status == Order.Status.CANCELLED and new_status != Order.Status.CANCELLED:
            if stock.quantity < order.quantity:
                return Response({"detail": "Insufficient stock to reactivate this order."}, status=status.HTTP_400_BAD_REQUEST)
            previous_quantity = stock.quantity
            stock.quantity -= order.quantity
            stock.updated_by = actor
            stock.save()
            StockMovement.objects.create(
                stock=stock,
                movement_type=StockMovement.MovementType.DECREASE,
                previous_quantity=previous_quantity,
                quantity_change=-order.quantity,
                new_quantity=stock.quantity,
                notes=f"Order {order.order_number} reactivated",
                updated_by=actor,
            )

        order.status = new_status
        order.save(update_fields=["status"])
        return Response(OrderReadSerializer(order).data)


class BillViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated, AllowedRolesPermission]
    role_map = {
        "list": [User.Role.SUPER_ADMIN, User.Role.SUPER_USER, User.Role.AGENT, User.Role.CUSTOMER],
        "retrieve": [User.Role.SUPER_ADMIN, User.Role.SUPER_USER, User.Role.AGENT, User.Role.CUSTOMER],
        "create": [User.Role.SUPER_ADMIN, User.Role.SUPER_USER, User.Role.AGENT],
        "request_bill": [User.Role.SUPER_ADMIN, User.Role.SUPER_USER, User.Role.AGENT],
        "update": [User.Role.SUPER_ADMIN, User.Role.SUPER_USER],
        "partial_update": [User.Role.SUPER_ADMIN, User.Role.SUPER_USER],
        "destroy": [User.Role.SUPER_ADMIN, User.Role.SUPER_USER],
        "mine": [User.Role.CUSTOMER, User.Role.AGENT],
        "download": [User.Role.SUPER_ADMIN, User.Role.SUPER_USER, User.Role.AGENT, User.Role.CUSTOMER],
        "receipt": [User.Role.SUPER_ADMIN, User.Role.SUPER_USER, User.Role.AGENT, User.Role.CUSTOMER],
        "pay": [User.Role.CUSTOMER, User.Role.SUPER_ADMIN, User.Role.SUPER_USER],
        "approve": [User.Role.SUPER_ADMIN, User.Role.SUPER_USER],
        "reject": [User.Role.SUPER_ADMIN, User.Role.SUPER_USER],
        "mark_paid": [User.Role.SUPER_ADMIN],
    }
    filterset_fields = ("status", "customer", "created_by")
    search_fields = ("invoice_number", "bill_number", "customer_name", "customer__full_name", "store_name", "product_service", "payment_purpose")
    ordering_fields = ("issued_on", "amount", "total_amount", "created_at")

    def get_permissions(self):
        if self.action in {"list", "retrieve", "download", "receipt", "mine", "create", "request_bill", "pay"}:
            return [AllowAny()]
        return [IsAuthenticated(), AllowedRolesPermission()]

    def get_serializer_class(self):
        if self.action == "request_bill":
            return BillRequestCreateSerializer
        if self.action in {"create", "update", "partial_update"}:
            return BillWriteSerializer
        if self.action == "mark_paid":
            return BillMarkPaidSerializer
        return BillReadSerializer

    def get_object(self):
        lookup_val = self.kwargs.get("pk") or self.kwargs.get("bill_number")
        obj = None
        if is_valid_object_id(lookup_val):
            obj = Bill.objects.filter(pk=lookup_val).first()
        if not obj:
            obj = (
                Bill.objects.filter(invoice_number=lookup_val).first()
                or Bill.objects.filter(bill_number=lookup_val).first()
            )
        if not obj:
            from rest_framework.exceptions import NotFound
            raise NotFound(f"Bill '{lookup_val}' not found.")
        self.check_object_permissions(self.request, obj)
        return obj

    def get_queryset(self):
        queryset = Bill.objects.select_related("customer", "order", "created_by").all()

        # Role-based scoping
        if getattr(self.request.user, "is_authenticated", False):
            user_role = getattr(self.request.user, "role", None)
            if user_role == User.Role.CUSTOMER:
                user_email = (getattr(self.request.user, "email", "") or "").lower()
                user_phone = getattr(self.request.user, "phone", "") or ""
                queryset = queryset.filter(
                    Q(customer=self.request.user)
                    | Q(customer_email__iexact=user_email)
                    | Q(customer_phone=user_phone)
                )
            elif user_role == User.Role.AGENT:
                scope = self.request.query_params.get("scope", "").strip().lower()
                if scope == "mine" or self.action == "mine":
                    agent_name = getattr(self.request.user, "full_name", "") or self.request.user.username
                    queryset = queryset.filter(
                        Q(created_by=self.request.user)
                        | Q(requested_by__iexact=agent_name)
                    )

        # Query parameter filters
        search_query = self.request.query_params.get("search", "").strip()
        if search_query:
            queryset = queryset.filter(
                Q(invoice_number__icontains=search_query)
                | Q(bill_number__icontains=search_query)
                | Q(customer_name__icontains=search_query)
                | Q(customer_email__icontains=search_query)
                | Q(store_name__icontains=search_query)
                | Q(store_id__icontains=search_query)
                | Q(product_service__icontains=search_query)
                | Q(payment_purpose__icontains=search_query)
                | Q(requested_by__icontains=search_query)
                | Q(company_name__icontains=search_query)
            )

        status_param = self.request.query_params.get("status", "").strip().lower()
        if status_param and status_param != "all":
            if status_param in ["paid", "completed"]:
                queryset = queryset.filter(Q(status__iexact="paid") | Q(status__iexact="completed"))
            elif status_param in ["pending", "pending_approval"]:
                queryset = queryset.filter(Q(status__iexact="pending") | Q(status__iexact="pending_approval"))
            elif status_param == "requested":
                queryset = queryset.filter(status__iexact="requested")
            elif status_param == "approved":
                queryset = queryset.filter(status__iexact="approved")
            elif status_param == "rejected":
                queryset = queryset.filter(status__iexact="rejected")
            else:
                queryset = queryset.filter(status__iexact=status_param)

        store_param = self.request.query_params.get("store", "").strip()
        if store_param and store_param.lower() != "all":
            queryset = queryset.filter(Q(store_name__icontains=store_param) | Q(store_id__icontains=store_param))

        company_param = self.request.query_params.get("company", "").strip()
        if company_param and company_param.lower() != "all":
            queryset = queryset.filter(company_name__icontains=company_param)

        purpose_param = self.request.query_params.get("purpose", "").strip()
        if purpose_param and purpose_param.lower() != "all":
            queryset = queryset.filter(
                Q(payment_purpose__icontains=purpose_param)
                | Q(product_service__icontains=purpose_param)
                | Q(request_type__icontains=purpose_param)
            )

        request_type_param = self.request.query_params.get("request_type", "").strip()
        if request_type_param and request_type_param.lower() != "all":
            queryset = queryset.filter(request_type__icontains=request_type_param)

        date_param = self.request.query_params.get("date", "").strip()
        if date_param:
            queryset = queryset.filter(
                Q(issued_on=date_param)
                | Q(due_date=date_param)
                | Q(paid_on=date_param)
            )

        return queryset

    def perform_create(self, serializer):
        created_by = (
            self.request.user
            if getattr(self.request.user, "is_authenticated", False)
            else User.objects.filter(role__in=[User.Role.AGENT, User.Role.SUPER_ADMIN]).first()
        )
        serializer.save(created_by=created_by)

    @action(detail=False, methods=["post"], url_path="request")
    def request_bill(self, request):
        if getattr(request.user, "is_authenticated", False) and request.user.role == User.Role.CUSTOMER:
            return Response(
                {"detail": "Retail customers cannot submit company bill requests."},
                status=status.HTTP_403_FORBIDDEN,
            )
        serializer = BillRequestCreateSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        bill = serializer.save()
        return Response(BillReadSerializer(bill).data, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=["get"], url_path="mine")
    def mine(self, request):
        if getattr(request.user, "is_authenticated", False):
            user_role = getattr(request.user, "role", None)
            if user_role == User.Role.CUSTOMER:
                queryset = self.get_queryset().filter(customer=request.user)
            elif user_role == User.Role.AGENT:
                agent_name = getattr(request.user, "full_name", "") or request.user.username
                queryset = self.get_queryset().filter(
                    Q(created_by=request.user) | Q(requested_by__iexact=agent_name)
                )
            else:
                queryset = self.get_queryset()
        else:
            queryset = self.get_queryset()
        serializer = BillReadSerializer(queryset, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=["post"], url_path="pay")
    def pay(self, request, pk=None, bill_number=None):
        bill = self.get_object()
        data = request.data.copy()
        data["bill"] = str(bill.id)
        data["invoice_number"] = bill.invoice_number
        serializer = PaymentPaySerializer(data=data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        payment = serializer.save()
        return Response(PaymentSerializer(payment).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"], url_path="approve")
    def approve(self, request, pk=None, bill_number=None):
        if getattr(request.user, "is_authenticated", False) and request.user.role not in [User.Role.SUPER_ADMIN, User.Role.SUPER_USER]:
            return Response(
                {"detail": "Only Super Admin or Super User can approve bill requests."},
                status=status.HTTP_403_FORBIDDEN,
            )
        bill = self.get_object()
        approver_name = getattr(request.user, "full_name", "") or getattr(request.user, "username", "Admin Approver")

        # For company bills, approve transitions status to 'approved'
        bill.status = Bill.Status.APPROVED
        bill.approved_by = approver_name
        bill.save(update_fields=["status", "approved_by"])

        # Also update any pending payment records linked to this bill
        bill.payments.filter(status__in=[Payment.Status.PENDING, Payment.Status.PENDING_APPROVAL]).update(
            status=Payment.Status.PAID,
            approved_by=approver_name,
            approved_at=timezone.now(),
        )
        return Response(BillReadSerializer(bill).data)

    @action(detail=True, methods=["post"], url_path="reject")
    def reject(self, request, pk=None, bill_number=None):
        if getattr(request.user, "is_authenticated", False) and request.user.role not in [User.Role.SUPER_ADMIN, User.Role.SUPER_USER]:
            return Response(
                {"detail": "Only Super Admin or Super User can reject bill requests."},
                status=status.HTTP_403_FORBIDDEN,
            )
        bill = self.get_object()
        reason = request.data.get("reason", "Bill request rejected by corporate management.")
        bill.status = Bill.Status.REJECTED
        bill.rejection_reason = reason
        bill.save(update_fields=["status", "rejection_reason"])
        return Response(BillReadSerializer(bill).data)

    @action(detail=True, methods=["post"], url_path="mark-paid")
    def mark_paid(self, request, pk=None, bill_number=None):
        # Super Admin EXCLUSIVE
        if not (getattr(request.user, "is_authenticated", False) and request.user.role == User.Role.SUPER_ADMIN):
            return Response(
                {"detail": "Only Super Admin has exclusive authority to mark bills as Paid."},
                status=status.HTTP_403_FORBIDDEN,
            )
        bill = self.get_object()
        serializer = BillMarkPaidSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        paid_by_name = getattr(request.user, "full_name", "") or getattr(request.user, "username", "Super Admin")
        bill.status = Bill.Status.PAID
        bill.paid_by = paid_by_name
        bill.paid_on = timezone.localdate()
        bill.save(update_fields=["status", "paid_by", "paid_on"])

        # Also mark any linked pending payments as paid
        bill.payments.filter(status__in=[Payment.Status.PENDING, Payment.Status.PENDING_APPROVAL]).update(
            status=Payment.Status.PAID,
            approved_by=paid_by_name,
            approved_at=timezone.now(),
        )

        return Response(BillReadSerializer(bill).data)

    @action(detail=True, methods=["get"], url_path="receipt")
    def receipt(self, request, pk=None, bill_number=None):
        bill = self.get_object()
        try:
            pdf_buffer = generate_company_bill_receipt_pdf(bill)
            response = HttpResponse(pdf_buffer.getvalue(), content_type="application/pdf")
            filename = f"receipt-{bill.bill_number or bill.invoice_number or 'bill'}.pdf"
            response["Content-Disposition"] = f'attachment; filename="{filename}"'
            return response
        except Exception as e:
            return Response(
                {"detail": f"Receipt generation error: {str(e)}", "bill": BillReadSerializer(bill).data},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

    @action(detail=True, methods=["get"], url_path="download")
    def download(self, request, pk=None, bill_number=None):
        bill = self.get_object()
        try:
            # Check if there is an associated payment with receipt
            latest_payment = bill.payments.order_by("-created_at").first()
            if latest_payment:
                pdf_buffer = generate_payment_receipt_pdf(latest_payment)
            else:
                pdf_buffer = generate_company_bill_receipt_pdf(bill)
            response = HttpResponse(pdf_buffer.getvalue(), content_type="application/pdf")
            inv_code = bill.invoice_number or bill.bill_number or "bill"
            response["Content-Disposition"] = f'attachment; filename="tax-invoice-{inv_code.lower()}.pdf"'
            return response
        except Exception:
            pass

        # Fallback text summary
        customer_name = bill.customer_name or (bill.customer.full_name if bill.customer else (bill.requested_by or "Valued Client"))
        total_val = bill.total_amount if bill.total_amount and bill.total_amount > 0 else bill.amount
        summary = "\n".join(
            [
                "EquityEdge Tax Invoice & Receipt",
                f"Invoice Number: {bill.invoice_number or bill.bill_number}",
                f"Customer/Requested By: {customer_name}",
                f"Amount: ₹{total_val:,.2f}",
                f"Status: {str(bill.status).title()}",
                f"Store: {bill.store_name}",
                f"Issued On: {bill.issued_on}",
                f"Due Date: {bill.due_date}",
            ]
        )
        response = HttpResponse(summary, content_type="text/plain; charset=utf-8")
        response["Content-Disposition"] = f'attachment; filename="{(bill.invoice_number or bill.bill_number).lower()}.txt"'
        return response


class PaymentViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated, AllowedRolesPermission]
    role_map = {
        "list": [User.Role.SUPER_ADMIN, User.Role.SUPER_USER, User.Role.AGENT, User.Role.CUSTOMER],
        "retrieve": [User.Role.SUPER_ADMIN, User.Role.SUPER_USER, User.Role.AGENT, User.Role.CUSTOMER],
        "create": [User.Role.CUSTOMER, User.Role.SUPER_ADMIN, User.Role.SUPER_USER],
        "pay": [User.Role.CUSTOMER, User.Role.SUPER_ADMIN, User.Role.SUPER_USER],
        "approve": [User.Role.SUPER_ADMIN, User.Role.SUPER_USER],
        "reject": [User.Role.SUPER_ADMIN, User.Role.SUPER_USER],
        "refund": [User.Role.SUPER_ADMIN],
        "receipt": [User.Role.SUPER_ADMIN, User.Role.SUPER_USER, User.Role.AGENT, User.Role.CUSTOMER],
        "analytics": [User.Role.SUPER_ADMIN, User.Role.SUPER_USER],
    }
    filterset_fields = ("bill", "status", "method")
    search_fields = ("reference", "payment_id", "invoice_number", "transaction_id", "customer_name", "customer__full_name")
    ordering_fields = ("paid_at", "amount", "created_at")

    def get_permissions(self):
        if self.action in {"list", "retrieve", "create", "pay", "receipt", "analytics"}:
            return [AllowAny()]
        return [IsAuthenticated(), AllowedRolesPermission()]

    def get_serializer_class(self):
        if self.action in {"create", "pay"}:
            return PaymentPaySerializer
        if self.action in {"approve", "reject", "refund"}:
            return PaymentActionSerializer
        return PaymentSerializer

    def get_object(self):
        lookup_val = self.kwargs.get("pk")
        obj = None
        if is_valid_object_id(lookup_val):
            obj = Payment.objects.filter(pk=lookup_val).first()
        if not obj:
            obj = (
                Payment.objects.filter(payment_id=lookup_val).first()
                or Payment.objects.filter(reference=lookup_val).first()
                or Payment.objects.filter(transaction_id=lookup_val).first()
            )
        if not obj:
            from rest_framework.exceptions import NotFound
            raise NotFound(f"Payment record '{lookup_val}' not found.")
        self.check_object_permissions(self.request, obj)
        return obj

    def get_queryset(self):
        queryset = Payment.objects.select_related("bill", "customer").all()

        # Role scoping
        if getattr(self.request.user, "is_authenticated", False):
            user_role = getattr(self.request.user, "role", None)
            if user_role == User.Role.CUSTOMER:
                user_email = (getattr(self.request.user, "email", "") or "").lower()
                user_phone = getattr(self.request.user, "phone", "") or ""
                queryset = queryset.filter(
                    Q(customer=self.request.user)
                    | Q(customer_email__iexact=user_email)
                    | Q(customer_phone=user_phone)
                )


        # Search parameter
        search_query = self.request.query_params.get("search", "").strip()
        if search_query:
            queryset = queryset.filter(
                Q(reference__icontains=search_query)
                | Q(payment_id__icontains=search_query)
                | Q(invoice_number__icontains=search_query)
                | Q(transaction_id__icontains=search_query)
                | Q(customer_name__icontains=search_query)
                | Q(upi_id__icontains=search_query)
            )

        # Status filter
        status_param = self.request.query_params.get("status", "").strip().lower()
        if status_param and status_param != "all":
            if status_param in ["paid", "completed"]:
                queryset = queryset.filter(Q(status__iexact="paid") | Q(status__iexact="completed"))
            elif status_param in ["pending", "pending_approval"]:
                queryset = queryset.filter(Q(status__iexact="pending") | Q(status__iexact="pending_approval"))
            else:
                queryset = queryset.filter(status__iexact=status_param)

        # Method filter
        method_param = self.request.query_params.get("method", "").strip().lower()
        if method_param and method_param != "all":
            queryset = queryset.filter(method__icontains=method_param)

        return queryset

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        payment = serializer.save()
        return Response(PaymentSerializer(payment).data, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=["post"], url_path="pay")
    def pay(self, request):
        serializer = PaymentPaySerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        payment = serializer.save()
        return Response(PaymentSerializer(payment).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"], url_path="approve")
    def approve(self, request, pk=None):
        if getattr(request.user, "is_authenticated", False) and request.user.role not in [User.Role.SUPER_ADMIN, User.Role.SUPER_USER]:
            return Response(
                {"detail": "Only Super Admin or Super User can approve customer payments."},
                status=status.HTTP_403_FORBIDDEN,
            )

        payment = self.get_object()
        approver_name = getattr(request.user, "full_name", "") or getattr(request.user, "username", "Admin Approver")

        payment.status = Payment.Status.PAID
        payment.approved_by = approver_name
        payment.approved_at = timezone.now()
        payment.save(update_fields=["status", "approved_by", "approved_at"])

        if payment.bill:
            payment.bill.status = Bill.Status.PAID
            payment.bill.paid_on = timezone.localdate()
            payment.bill.save(update_fields=["status", "paid_on"])

        return Response(PaymentSerializer(payment).data)

    @action(detail=True, methods=["post"], url_path="reject")
    def reject(self, request, pk=None):
        if getattr(request.user, "is_authenticated", False) and request.user.role not in [User.Role.SUPER_ADMIN, User.Role.SUPER_USER]:
            return Response(
                {"detail": "Only Super Admin or Super User can reject customer payments."},
                status=status.HTTP_403_FORBIDDEN,
            )

        payment = self.get_object()
        reason = request.data.get("reason", "Payment verification failed or invalid reference.")

        payment.status = Payment.Status.REJECTED
        payment.rejection_reason = reason
        payment.save(update_fields=["status", "rejection_reason"])

        if payment.bill:
            # Revert bill to unpaid so customer can re-attempt
            payment.bill.status = Bill.Status.UNPAID
            payment.bill.save(update_fields=["status"])

        return Response(PaymentSerializer(payment).data)

    @action(detail=True, methods=["post"], url_path="refund")
    def refund(self, request, pk=None):
        if getattr(request.user, "is_authenticated", False) and request.user.role != User.Role.SUPER_ADMIN:
            return Response(
                {"detail": "Only Super Admin has authority to process payment refunds."},
                status=status.HTTP_403_FORBIDDEN,
            )

        payment = self.get_object()
        reason = request.data.get("reason", "Customer requested refund / duplicate payment reversal.")

        payment.status = Payment.Status.REFUNDED
        payment.refund_reason = reason
        payment.save(update_fields=["status", "refund_reason"])

        if payment.bill:
            payment.bill.status = Bill.Status.REFUNDED
            payment.bill.save(update_fields=["status"])

        return Response(PaymentSerializer(payment).data)

    @action(detail=True, methods=["get"], url_path="receipt")
    def receipt(self, request, pk=None):
        payment = self.get_object()
        try:
            pdf_buffer = generate_payment_receipt_pdf(payment)
            response = HttpResponse(pdf_buffer.getvalue(), content_type="application/pdf")
            filename = f"receipt-{payment.payment_id or payment.reference}.pdf"
            response["Content-Disposition"] = f'inline; filename="{filename}"'
            return response
        except Exception as e:
            return Response(
                {"detail": f"Receipt generation error: {str(e)}", "payment": PaymentSerializer(payment).data},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

    @action(detail=False, methods=["get"], url_path="analytics")
    def analytics(self, request):
        today = timezone.localdate()

        paid_statuses = [Payment.Status.PAID, Payment.Status.COMPLETED, "paid", "completed"]
        pending_statuses = [Payment.Status.PENDING, Payment.Status.PENDING_APPROVAL, "pending", "pending_approval"]
        rejected_statuses = [Payment.Status.REJECTED, Payment.Status.FAILED, "rejected", "failed"]
        refunded_statuses = [Payment.Status.REFUNDED, "refunded"]

        all_payments = list(Payment.objects.all())
        paid_payments = [p for p in all_payments if p.status in paid_statuses]
        pending_payments = [p for p in all_payments if p.status in pending_statuses]
        rejected_payments = [p for p in all_payments if p.status in rejected_statuses]
        refunded_payments = [p for p in all_payments if p.status in refunded_statuses]

        total_revenue = sum(
            (Decimal(str(p.amount)) for p in paid_payments if getattr(p, "amount", None) is not None),
            Decimal("0.00"),
        )

        today_payments = [
            p for p in paid_payments
            if getattr(p, "paid_at", None) and timezone.localtime(p.paid_at).date() == today
        ]
        today_collection = sum(
            (Decimal(str(p.amount)) for p in today_payments if getattr(p, "amount", None) is not None),
            Decimal("0.00"),
        )

        all_bills = list(Bill.objects.all())
        total_bills = len(all_bills)
        unpaid_bills = len([b for b in all_bills if b.status in [Bill.Status.UNPAID, "unpaid"]])

        return Response(
            {
                "total_revenue": float(total_revenue),
                "total_revenue_display": f"₹{total_revenue:,.2f}",
                "today_collection": float(today_collection),
                "today_collection_display": f"₹{today_collection:,.2f}",
                "pending_count": len(pending_payments),
                "paid_count": len(paid_payments),
                "rejected_count": len(rejected_payments),
                "refunded_count": len(refunded_payments),
                "total_bills": total_bills,
                "unpaid_bills": unpaid_bills,
            }
        )

