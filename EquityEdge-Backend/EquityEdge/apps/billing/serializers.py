from datetime import timedelta
from decimal import Decimal

from django.utils import timezone
from rest_framework import serializers

from apps.accounts.models import User
from apps.inventory.models import Stock
from apps.products.models import Product

from .models import Bill, Order, Payment


def is_valid_object_id(val) -> bool:
    if isinstance(val, str) and len(val) == 24:
        try:
            int(val, 16)
            return True
        except ValueError:
            return False
    return False


ORDER_STATUS_LABELS = {
    Order.Status.PENDING: "Pending",
    Order.Status.PROCESSING: "Processing",
    Order.Status.COMPLETED: "Completed",
    Order.Status.CANCELLED: "Cancelled",
}
ORDER_STATUS_INPUTS = {value.lower(): key for key, value in ORDER_STATUS_LABELS.items()}

BILL_STATUS_LABELS = {
    Bill.Status.REQUESTED: "Requested",
    Bill.Status.UNPAID: "Unpaid",
    Bill.Status.PENDING: "Pending",
    Bill.Status.APPROVED: "Approved",
    Bill.Status.PAID: "Paid",
    Bill.Status.REJECTED: "Rejected",
    Bill.Status.REFUNDED: "Refunded",
    Bill.Status.PENDING_APPROVAL: "Pending",
    Bill.Status.OVERDUE: "Overdue",
    "completed": "Paid",
}
BILL_STATUS_INPUTS = {
    "requested": Bill.Status.REQUESTED,
    "unpaid": Bill.Status.UNPAID,
    "pending": Bill.Status.PENDING,
    "approved": Bill.Status.APPROVED,
    "paid": Bill.Status.PAID,
    "rejected": Bill.Status.REJECTED,
    "refunded": Bill.Status.REFUNDED,
    "pending_approval": Bill.Status.PENDING,
    "pending approval": Bill.Status.PENDING,
    "overdue": Bill.Status.OVERDUE,
    "completed": Bill.Status.PAID,
}

PAYMENT_STATUS_LABELS = {
    Payment.Status.UNPAID: "Unpaid",
    Payment.Status.PENDING: "Pending",
    Payment.Status.APPROVED: "Approved",
    Payment.Status.PAID: "Paid",
    Payment.Status.REJECTED: "Rejected",
    Payment.Status.REFUNDED: "Refunded",
    Payment.Status.COMPLETED: "Paid",
    Payment.Status.PENDING_APPROVAL: "Pending",
    Payment.Status.FAILED: "Rejected",
}


def format_currency(value: Decimal | float | int) -> str:
    try:
        return f"₹{Decimal(str(value)):,.2f}"
    except Exception:
        return f"₹{value}"


def clean_decimal(value):
    try:
        return float(Decimal(str(value)))
    except Exception:
        return 0.0


def serialize_order_status(value: str) -> str:
    return ORDER_STATUS_LABELS.get(value, value)


def parse_order_status(value: str) -> str:
    return ORDER_STATUS_INPUTS.get(str(value).strip().lower(), value)


def serialize_bill_status(value: str) -> str:
    return BILL_STATUS_LABELS.get(str(value).lower(), str(value).title())


def parse_bill_status(value: str) -> str:
    return BILL_STATUS_INPUTS.get(str(value).strip().lower(), value)


class OrderWriteSerializer(serializers.ModelSerializer):
    id = serializers.CharField(read_only=True)
    customer = serializers.CharField(source="customer_id", read_only=True)
    product = serializers.PrimaryKeyRelatedField(queryset=Product.objects.filter(is_active=True), pk_field=serializers.CharField())

    class Meta:
        model = Order
        fields = (
            "id",
            "order_number",
            "customer",
            "product",
            "quantity",
            "unit_price",
            "total_amount",
            "status",
            "order_date",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "order_number", "customer", "unit_price", "total_amount", "status", "created_at", "updated_at")

    def validate(self, attrs):
        product = attrs["product"]
        quantity = attrs["quantity"]

        if quantity <= 0:
            raise serializers.ValidationError({"quantity": "Quantity must be greater than zero."})

        try:
            stock = product.stock
        except Exception:
            stock, _ = Stock.objects.get_or_create(
                product=product,
                defaults={"quantity": 100, "status": Stock.Status.ACTIVE, "updated_by": attrs.get("customer")}
            )

        if stock.quantity < quantity:
            raise serializers.ValidationError({"quantity": f"Only {stock.quantity} units are available in stock."})

        attrs["unit_price"] = product.unit_price
        attrs["total_amount"] = product.unit_price * quantity
        return attrs

    def to_representation(self, instance):
        return OrderReadSerializer(instance, context=self.context).data



class OrderReadSerializer(serializers.ModelSerializer):
    id = serializers.CharField(source="order_number", read_only=True)
    customer = serializers.CharField(source="customer.full_name", read_only=True)
    product = serializers.CharField(source="product.name", read_only=True)
    unit_price = serializers.SerializerMethodField()
    total = serializers.SerializerMethodField()
    status = serializers.SerializerMethodField()
    date = serializers.DateField(source="order_date", read_only=True)

    class Meta:
        model = Order
        fields = (
            "id",
            "order_number",
            "customer",
            "product",
            "quantity",
            "unit_price",
            "total",
            "status",
            "date",
            "order_date",
            "created_at",
            "updated_at",
        )
        read_only_fields = fields

    def get_unit_price(self, obj):
        return format_currency(obj.unit_price)

    def get_total(self, obj):
        return format_currency(obj.total_amount)

    def get_status(self, obj):
        return serialize_order_status(obj.status)


class OrderStatusSerializer(serializers.Serializer):
    status = serializers.CharField()

    def validate_status(self, value):
        parsed = parse_order_status(value)
        if parsed not in Order.Status.values:
            raise serializers.ValidationError("Invalid order status.")
        return parsed


class BillWriteSerializer(serializers.ModelSerializer):
    id = serializers.CharField(read_only=True)
    customer = serializers.PrimaryKeyRelatedField(queryset=User.objects.all(), required=False, allow_null=True, pk_field=serializers.CharField())
    order = serializers.PrimaryKeyRelatedField(queryset=Order.objects.all(), required=False, allow_null=True, pk_field=serializers.CharField())
    company_name = serializers.CharField(required=False, default="EquityEdge Technologies Pvt. Ltd.")
    request_type = serializers.CharField(required=False, default=Bill.RequestType.MAINTENANCE)
    payment_purpose = serializers.CharField(required=False, allow_blank=True)
    description = serializers.CharField(required=False, allow_blank=True)
    attachment = serializers.CharField(required=False, allow_blank=True)
    requested_by = serializers.CharField(required=False, allow_blank=True)
    approved_by = serializers.CharField(required=False, allow_blank=True)
    paid_by = serializers.CharField(required=False, allow_blank=True)
    rejection_reason = serializers.CharField(required=False, allow_blank=True)

    class Meta:
        model = Bill
        fields = (
            "id",
            "bill_number",
            "invoice_number",
            "company_name",
            "customer",
            "customer_name",
            "customer_email",
            "customer_phone",
            "store_id",
            "store_name",
            "request_type",
            "payment_purpose",
            "product_service",
            "quantity",
            "unit_price",
            "subtotal",
            "gst_rate",
            "gst_amount",
            "cgst_amount",
            "sgst_amount",
            "total_amount",
            "gst",
            "amount",
            "description",
            "attachment",
            "requested_by",
            "approved_by",
            "paid_by",
            "rejection_reason",
            "order",
            "created_by",
            "status",
            "issued_on",
            "due_date",
            "paid_on",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "bill_number", "created_by", "paid_on", "created_at", "updated_at")

    def to_internal_value(self, data):
        data = data.copy()
        if "status" in data:
            data["status"] = parse_bill_status(data["status"])
        return super().to_internal_value(data)

    def validate(self, attrs):
        order = attrs.get("order") or getattr(self.instance, "order", None)
        customer = attrs.get("customer") or getattr(self.instance, "customer", None)

        if order:
            customer = customer or order.customer
            attrs["customer"] = customer
            attrs.setdefault("amount", order.total_amount)

        if not customer:
            if attrs.get("customer_email"):
                customer = User.objects.filter(email__iexact=attrs["customer_email"].strip()).first()
            if not customer and attrs.get("customer_phone"):
                customer = User.objects.filter(phone=attrs["customer_phone"].strip()).first()
            if not customer and attrs.get("customer_name"):
                customer = User.objects.filter(full_name__iexact=attrs["customer_name"].strip()).first()
            if customer:
                attrs["customer"] = customer

        if customer:
            attrs.setdefault("customer_name", customer.full_name)
            attrs.setdefault("customer_email", customer.email)
            attrs.setdefault("customer_phone", customer.phone)

        qty = attrs.get("quantity", 1)

        u_price = attrs.get("unit_price")
        if u_price and Decimal(str(u_price)) > 0:
            rate = attrs.get("gst_rate", Decimal("18.00"))
            subtotal = Decimal(str(u_price)) * qty
            gst = (subtotal * (rate / Decimal("100.00"))).quantize(Decimal("0.01"))
            cgst = (gst / Decimal("2.00")).quantize(Decimal("0.01"))
            sgst = (gst - cgst).quantize(Decimal("0.01"))
            total = subtotal + gst

            attrs["subtotal"] = subtotal
            attrs["gst_amount"] = gst
            attrs["cgst_amount"] = cgst
            attrs["sgst_amount"] = sgst
            attrs["total_amount"] = total
            attrs["amount"] = total

        issued_on = attrs.get("issued_on") or getattr(self.instance, "issued_on", timezone.localdate())
        attrs.setdefault("due_date", issued_on + timedelta(days=7))
        attrs.setdefault("status", Bill.Status.UNPAID)
        return attrs

    def to_representation(self, instance):
        return BillReadSerializer(instance, context=self.context).data


class BillRequestCreateSerializer(serializers.ModelSerializer):
    amount = serializers.DecimalField(max_digits=14, decimal_places=2)
    gst = serializers.DecimalField(max_digits=14, decimal_places=2, required=False, default=Decimal("0.00"))
    request_type = serializers.CharField(required=False, default=Bill.RequestType.MAINTENANCE)
    payment_purpose = serializers.CharField(required=True)
    company_name = serializers.CharField(required=False, default="EquityEdge Technologies Pvt. Ltd.")
    store_name = serializers.CharField(required=False, allow_blank=True)
    store_id = serializers.CharField(required=False, allow_blank=True)
    due_date = serializers.DateField(required=False, allow_null=True)
    description = serializers.CharField(required=False, allow_blank=True)
    attachment = serializers.CharField(required=False, allow_blank=True)
    requested_by = serializers.CharField(required=False, allow_blank=True)

    class Meta:
        model = Bill
        fields = (
            "id",
            "company_name",
            "store_name",
            "store_id",
            "request_type",
            "payment_purpose",
            "amount",
            "gst",
            "due_date",
            "description",
            "attachment",
            "requested_by",
        )
        read_only_fields = ("id",)

    def validate(self, attrs):
        amount = attrs.get("amount", Decimal("0.00"))
        if amount <= 0:
            raise serializers.ValidationError({"amount": "Amount must be greater than zero."})

        request = self.context.get("request")
        user = getattr(request, "user", None) if request else None

        if not attrs.get("requested_by"):
            if user and getattr(user, "is_authenticated", False):
                attrs["requested_by"] = getattr(user, "full_name", "") or user.username
            else:
                attrs["requested_by"] = "Store Operational Agent"

        if not attrs.get("store_name"):
            attrs["store_name"] = "EquityEdge Mumbai Flagship Hub"
        if not attrs.get("store_id"):
            attrs["store_id"] = "STR-001"

        if not attrs.get("due_date"):
            attrs["due_date"] = timezone.localdate() + timedelta(days=7)

        gst_val = attrs.get("gst")
        if gst_val is None or gst_val == Decimal("0.00"):
            attrs["gst"] = (Decimal(str(amount)) * Decimal("0.18")).quantize(Decimal("0.01"))

        return attrs

    def create(self, validated_data):
        request = self.context.get("request")
        user = getattr(request, "user", None) if request else None
        created_by = user if user and getattr(user, "is_authenticated", False) else None

        amount = Decimal(str(validated_data["amount"]))
        gst = Decimal(str(validated_data.get("gst", "0.00")))
        total_amount = amount + gst

        bill = Bill.objects.create(
            company_name=validated_data.get("company_name", "EquityEdge Technologies Pvt. Ltd."),
            store_name=validated_data.get("store_name", "EquityEdge Mumbai Flagship Hub"),
            store_id=validated_data.get("store_id", "STR-001"),
            request_type=validated_data.get("request_type", Bill.RequestType.MAINTENANCE),
            payment_purpose=validated_data["payment_purpose"],
            product_service=validated_data["payment_purpose"],
            amount=amount,
            gst=gst,
            subtotal=amount,
            gst_amount=gst,
            cgst_amount=(gst / Decimal("2.00")).quantize(Decimal("0.01")),
            sgst_amount=(gst - (gst / Decimal("2.00")).quantize(Decimal("0.01"))),
            total_amount=total_amount,
            due_date=validated_data.get("due_date"),
            description=validated_data.get("description", ""),
            attachment=validated_data.get("attachment", ""),
            requested_by=validated_data.get("requested_by", ""),
            created_by=created_by,
            status=Bill.Status.REQUESTED,
        )
        return bill

    def to_representation(self, instance):
        return BillReadSerializer(instance, context=self.context).data


class BillMarkPaidSerializer(serializers.Serializer):
    payment_method = serializers.CharField(required=False, default="corporate_escrow")
    transaction_id = serializers.CharField(required=False, allow_blank=True)
    notes = serializers.CharField(required=False, allow_blank=True)


class BillReadSerializer(serializers.ModelSerializer):
    id = serializers.SerializerMethodField()
    bill_id = serializers.SerializerMethodField()
    customer_id = serializers.SerializerMethodField()
    customer = serializers.SerializerMethodField()
    amount = serializers.SerializerMethodField()
    raw_amount = serializers.SerializerMethodField()
    subtotal = serializers.SerializerMethodField()
    gst = serializers.SerializerMethodField()
    gst_amount = serializers.SerializerMethodField()
    cgst_amount = serializers.SerializerMethodField()
    sgst_amount = serializers.SerializerMethodField()
    total_amount = serializers.SerializerMethodField()
    status = serializers.SerializerMethodField()
    date = serializers.DateField(source="issued_on", read_only=True)
    order_number = serializers.CharField(source="order.order_number", read_only=True)

    class Meta:
        model = Bill
        fields = (
            "id",
            "bill_id",
            "bill_number",
            "invoice_number",
            "company_name",
            "customer",
            "customer_id",
            "customer_name",
            "customer_email",
            "customer_phone",
            "store_id",
            "store_name",
            "request_type",
            "payment_purpose",
            "product_service",
            "quantity",
            "unit_price",
            "subtotal",
            "gst_rate",
            "gst",
            "gst_amount",
            "cgst_amount",
            "sgst_amount",
            "total_amount",
            "amount",
            "raw_amount",
            "description",
            "attachment",
            "requested_by",
            "approved_by",
            "paid_by",
            "rejection_reason",
            "status",
            "date",
            "issued_on",
            "due_date",
            "paid_on",
            "order_number",
            "created_at",
            "updated_at",
        )
        read_only_fields = fields

    def get_id(self, obj):
        return obj.invoice_number or obj.bill_number or str(obj.id)

    def get_bill_id(self, obj):
        return str(obj.id)

    def get_customer_id(self, obj):
        return str(obj.customer_id) if obj.customer_id else ""

    def get_customer(self, obj):
        return obj.customer_name or (obj.customer.full_name if obj.customer else (obj.requested_by or "Corporate Treasury"))

    def get_amount(self, obj):
        val = obj.total_amount if obj.total_amount and obj.total_amount > 0 else obj.amount
        return format_currency(val)

    def get_raw_amount(self, obj):
        val = obj.total_amount if obj.total_amount and obj.total_amount > 0 else obj.amount
        return clean_decimal(val)

    def get_subtotal(self, obj):
        return clean_decimal(obj.subtotal)

    def get_gst(self, obj):
        val = obj.gst if obj.gst is not None and obj.gst > 0 else obj.gst_amount
        return clean_decimal(val)

    def get_gst_amount(self, obj):
        return clean_decimal(obj.gst_amount)

    def get_cgst_amount(self, obj):
        return clean_decimal(obj.cgst_amount)

    def get_sgst_amount(self, obj):
        return clean_decimal(obj.sgst_amount)

    def get_total_amount(self, obj):
        return clean_decimal(obj.total_amount or obj.amount)

    def get_status(self, obj):
        return serialize_bill_status(obj.status)


def normalize_payment_method(val: str) -> str:
    v = str(val).strip().lower().replace(" ", "_")
    if "phonepe" in v:
        return Payment.Method.PHONEPE
    if "gpay" in v or "google" in v:
        return Payment.Method.GPAY
    if "paytm" in v:
        return Payment.Method.PAYTM
    if "bhim" in v:
        return Payment.Method.BHIM
    if "debit" in v:
        return Payment.Method.DEBIT_CARD
    if "credit" in v:
        return Payment.Method.CREDIT_CARD
    if "card" in v:
        return Payment.Method.CARD
    if "net" in v or "bank" in v or "transfer" in v:
        return Payment.Method.NET_BANKING
    if "cash" in v:
        return Payment.Method.CASH
    return Payment.Method.UPI


class PaymentSerializer(serializers.ModelSerializer):
    id = serializers.SerializerMethodField()
    payment_id = serializers.SerializerMethodField()
    bill_id = serializers.SerializerMethodField()
    customer_id = serializers.SerializerMethodField()
    bill_number = serializers.CharField(source="bill.bill_number", read_only=True)
    invoice_number = serializers.CharField(source="bill.invoice_number", read_only=True)
    customer_name = serializers.CharField(source="customer.full_name", read_only=True)
    amount = serializers.SerializerMethodField()
    raw_amount = serializers.SerializerMethodField()
    status = serializers.SerializerMethodField()
    method_display = serializers.CharField(source="get_method_display", read_only=True)
    date = serializers.SerializerMethodField()

    class Meta:
        model = Payment
        fields = (
            "id",
            "payment_id",
            "reference",
            "bill_id",
            "bill_number",
            "invoice_number",
            "customer_id",
            "customer_name",
            "amount",
            "raw_amount",
            "method",
            "method_display",
            "upi_id",
            "transaction_id",
            "status",
            "approved_by",
            "approved_at",
            "rejection_reason",
            "refund_reason",
            "receipt_url",
            "date",
            "paid_at",
            "created_at",
        )
        read_only_fields = fields

    def get_id(self, obj):
        return str(obj.id)

    def get_payment_id(self, obj):
        return obj.payment_id or obj.reference or str(obj.id)

    def get_bill_id(self, obj):
        return str(obj.bill_id) if obj.bill_id else ""

    def get_customer_id(self, obj):
        return str(obj.customer_id) if obj.customer_id else ""

    def get_amount(self, obj):
        return format_currency(obj.amount)

    def get_raw_amount(self, obj):
        return clean_decimal(obj.amount)

    def get_status(self, obj):
        return PAYMENT_STATUS_LABELS.get(str(obj.status).lower(), str(obj.status).title())

    def get_date(self, obj):
        dt = obj.paid_at or obj.created_at
        return dt.strftime("%d %b %Y, %I:%M %p") if dt else ""


class PaymentPaySerializer(serializers.Serializer):
    bill = serializers.CharField(required=False)
    bill_id = serializers.CharField(required=False)
    invoice_number = serializers.CharField(required=False)
    amount = serializers.DecimalField(max_digits=14, decimal_places=2, required=False)
    payment_method = serializers.CharField(default="upi")
    method = serializers.CharField(required=False)
    upi_id = serializers.CharField(required=False, allow_blank=True)
    transaction_id = serializers.CharField(required=False, allow_blank=True)
    notes = serializers.CharField(required=False, allow_blank=True)

    def to_internal_value(self, data):
        data = data.copy()
        raw_method = data.get("payment_method") or data.get("method") or "upi"
        data["payment_method"] = normalize_payment_method(raw_method)
        return super().to_internal_value(data)

    def validate(self, attrs):
        bill_ref = attrs.get("bill") or attrs.get("bill_id") or attrs.get("invoice_number")
        if not bill_ref:
            raise serializers.ValidationError({"bill": "Bill ID or Invoice Number is required."})

        queryset = Bill.objects.all()
        bill = None
        if is_valid_object_id(bill_ref):
            bill = queryset.filter(pk=bill_ref).first()
        if not bill:
            bill = (
                queryset.filter(invoice_number=bill_ref).first()
                or queryset.filter(bill_number=bill_ref).first()
            )
        if not bill:
            raise serializers.ValidationError({"bill": f"Bill '{bill_ref}' not found."})


        if bill.status in [Bill.Status.PAID, "completed"]:
            raise serializers.ValidationError("This bill has already been paid in full.")

        request_user = self.context["request"].user
        if getattr(request_user, "is_authenticated", False):
            if getattr(request_user, "role", None) == User.Role.CUSTOMER:
                user_id_str = str(getattr(request_user, "id", ""))
                bill_cust_id_str = str(getattr(bill, "customer_id", ""))
                user_email = (getattr(request_user, "email", "") or "").lower()
                bill_email = (getattr(bill, "customer_email", "") or "").lower()
                user_phone = getattr(request_user, "phone", "") or ""
                bill_phone = getattr(bill, "customer_phone", "") or ""

                match_id = bool(user_id_str and user_id_str == bill_cust_id_str)
                match_email = bool(user_email and user_email == bill_email)
                match_phone = bool(user_phone and user_phone == bill_phone)

                if not (match_id or match_email or match_phone):
                    raise serializers.ValidationError("You can only pay your own bills.")


        amount = attrs.get("amount") or bill.total_amount or bill.amount
        if amount <= 0:
            raise serializers.ValidationError({"amount": "Payment amount must be greater than zero."})

        attrs["bill_obj"] = bill
        attrs["amount"] = amount
        return attrs

    def create(self, validated_data):
        bill = validated_data["bill_obj"]
        request_user = self.context["request"].user
        customer = bill.customer or (request_user if getattr(request_user, "is_authenticated", False) else None)

        is_admin = getattr(request_user, "is_authenticated", False) and getattr(request_user, "role", None) in [
            User.Role.SUPER_ADMIN,
            User.Role.SUPER_USER,
        ]

        payment_status = Payment.Status.PAID if is_admin else Payment.Status.PENDING
        bill_status = Bill.Status.PAID if is_admin else Bill.Status.PENDING

        payment = Payment.objects.create(
            bill=bill,
            customer=customer,
            customer_name=bill.customer_name or (customer.full_name if customer else ""),
            invoice_number=bill.invoice_number or bill.bill_number,
            amount=validated_data["amount"],
            method=validated_data["payment_method"],
            upi_id=validated_data.get("upi_id", ""),
            transaction_id=validated_data.get("transaction_id", ""),
            status=payment_status,
            approved_by="Admin Immediate Gateway" if is_admin else "",
            approved_at=timezone.now() if is_admin else None,
        )

        bill.status = bill_status
        if is_admin:
            bill.paid_on = timezone.localdate()
            bill.save(update_fields=["status", "paid_on"])
        else:
            bill.save(update_fields=["status"])

        return payment


class PaymentActionSerializer(serializers.Serializer):
    reason = serializers.CharField(required=False, allow_blank=True)


BillPaySerializer = PaymentPaySerializer
PaymentCreateSerializer = PaymentPaySerializer
