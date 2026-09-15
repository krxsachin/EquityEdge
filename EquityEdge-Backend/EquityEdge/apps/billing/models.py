from datetime import timedelta
from decimal import Decimal

from django.conf import settings
from django.db import models
from django.utils import timezone


def generate_code(model, field_name: str, prefix: str, width: int = 4) -> str:
    existing = list(model.objects.filter(**{f"{field_name}__startswith": f"{prefix}-"}).values_list(field_name, flat=True))
    existing_nums = set()
    for val in existing:
        try:
            num = int(str(val).split("-")[-1])
            existing_nums.add(num)
        except (TypeError, ValueError):
            pass
    next_num = max(existing_nums, default=0) + 1
    return f"{prefix}-{next_num:0{width}d}"


class TimeStampedModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class Order(TimeStampedModel):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        PROCESSING = "processing", "Processing"
        COMPLETED = "completed", "Completed"
        CANCELLED = "cancelled", "Cancelled"

    order_number = models.CharField(max_length=20, unique=True, blank=True)
    customer = models.ForeignKey(settings.AUTH_USER_MODEL, related_name="orders", on_delete=models.CASCADE)
    product = models.ForeignKey("products.Product", related_name="orders", on_delete=models.PROTECT)
    quantity = models.PositiveIntegerField()
    unit_price = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    total_amount = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0.00"))
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    order_date = models.DateField(default=timezone.localdate)

    class Meta:
        ordering = ("-order_date", "-id")

    def save(self, *args, **kwargs):
        if not self.order_number:
            self.order_number = generate_code(Order, "order_number", "ORD")
        if not self.unit_price:
            self.unit_price = self.product.unit_price
        self.total_amount = self.unit_price * self.quantity
        super().save(*args, **kwargs)

    def __str__(self):
        return self.order_number


class Bill(TimeStampedModel):
    class RequestType(models.TextChoices):
        STORE_RENT = "Store Rent", "Store Rent"
        ELECTRICITY_BILL = "Electricity Bill", "Electricity Bill"
        INTERNET_BILL = "Internet Bill", "Internet Bill"
        WATER_BILL = "Water Bill", "Water Bill"
        MAINTENANCE = "Maintenance", "Maintenance"
        OFFICE_SUPPLIES = "Office Supplies", "Office Supplies"
        EQUIPMENT_PURCHASE = "Equipment Purchase", "Equipment Purchase"
        STAFF_EXPENSE = "Staff Expense", "Staff Expense"
        MARKETING_EXPENSE = "Marketing Expense", "Marketing Expense"
        OTHER = "Other", "Other"

    class Status(models.TextChoices):
        REQUESTED = "requested", "Requested"
        PENDING = "pending", "Pending Approval"
        APPROVED = "approved", "Approved"
        PAID = "paid", "Paid"
        REJECTED = "rejected", "Rejected"
        # Backward-compatibility choices
        UNPAID = "unpaid", "Unpaid"
        REFUNDED = "refunded", "Refunded"
        PENDING_APPROVAL = "pending_approval", "Pending Approval"
        OVERDUE = "overdue", "Overdue"

    bill_number = models.CharField(max_length=20, unique=True, blank=True)
    invoice_number = models.CharField(max_length=30, unique=True, blank=True, null=True)
    company_name = models.CharField(max_length=150, default="EquityEdge Technologies Pvt. Ltd.")
    customer = models.ForeignKey(settings.AUTH_USER_MODEL, related_name="bills", on_delete=models.CASCADE, null=True, blank=True)
    customer_name = models.CharField(max_length=150, blank=True)
    customer_email = models.EmailField(blank=True)
    customer_phone = models.CharField(max_length=30, blank=True)
    store_id = models.CharField(max_length=50, blank=True)
    store_name = models.CharField(max_length=150, blank=True)
    request_type = models.CharField(max_length=50, choices=RequestType.choices, default=RequestType.MAINTENANCE)
    payment_purpose = models.CharField(max_length=255, blank=True)
    product_service = models.CharField(max_length=200, blank=True)
    quantity = models.PositiveIntegerField(default=1)
    unit_price = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0.00"))
    subtotal = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0.00"))
    gst_rate = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal("18.00"))
    gst_amount = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0.00"))
    cgst_amount = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0.00"))
    sgst_amount = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0.00"))
    total_amount = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0.00"))
    gst = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0.00"), blank=True, null=True)
    amount = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0.00"))
    description = models.TextField(blank=True)
    attachment = models.TextField(blank=True)
    requested_by = models.CharField(max_length=150, blank=True)
    approved_by = models.CharField(max_length=150, blank=True)
    paid_by = models.CharField(max_length=150, blank=True)
    rejection_reason = models.TextField(blank=True)
    order = models.ForeignKey(Order, related_name="bills", on_delete=models.SET_NULL, null=True, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        related_name="bills_created",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    status = models.CharField(max_length=25, choices=Status.choices, default=Status.REQUESTED)
    issued_on = models.DateField(default=timezone.localdate)
    due_date = models.DateField(null=True, blank=True)
    paid_on = models.DateField(null=True, blank=True)

    class Meta:
        ordering = ("-created_at", "-issued_on", "-id")

    def save(self, *args, **kwargs):
        if not self.bill_number:
            self.bill_number = generate_code(Bill, "bill_number", "BILL")
        if not self.invoice_number:
            num_part = self.bill_number.replace("BILL-", "").replace("INV-", "")
            self.invoice_number = f"INV-{num_part}"

        if not self.company_name:
            self.company_name = "EquityEdge Technologies Pvt. Ltd."

        # Customer details fallback
        if self.customer:
            if not self.customer_name:
                self.customer_name = getattr(self.customer, "full_name", "") or self.customer.username
            if not self.customer_email:
                self.customer_email = getattr(self.customer, "email", "")
            if not self.customer_phone:
                self.customer_phone = getattr(self.customer, "phone", "")

        # Store fallback
        if not self.store_name:
            self.store_name = "EquityEdge Mumbai Flagship Hub"
        if not self.store_id:
            self.store_id = "STR-001"

        # Product/Service & Purpose alignment
        if not self.payment_purpose and self.product_service:
            self.payment_purpose = self.product_service
        elif not self.product_service and self.payment_purpose:
            self.product_service = self.payment_purpose
        elif not self.product_service and not self.payment_purpose:
            self.product_service = f"{self.request_type} - {self.store_name}"
            self.payment_purpose = self.product_service

        # Financial Calculations
        if self.order and not self.amount and not self.total_amount:
            self.amount = self.order.total_amount

        if self.unit_price and self.unit_price > 0:
            self.subtotal = Decimal(str(self.unit_price)) * self.quantity
            self.gst_amount = (self.subtotal * (self.gst_rate / Decimal("100.00"))).quantize(Decimal("0.01"))
            self.cgst_amount = (self.gst_amount / Decimal("2.00")).quantize(Decimal("0.01"))
            self.sgst_amount = (self.gst_amount - self.cgst_amount).quantize(Decimal("0.01"))
            self.total_amount = self.subtotal + self.gst_amount
            self.amount = self.total_amount
        elif self.amount and self.amount > 0 and (not self.total_amount or self.total_amount == 0):
            self.total_amount = Decimal(str(self.amount))
            if self.gst and self.gst > 0:
                self.gst_amount = Decimal(str(self.gst))
                self.cgst_amount = (self.gst_amount / Decimal("2.00")).quantize(Decimal("0.01"))
                self.sgst_amount = (self.gst_amount - self.cgst_amount).quantize(Decimal("0.01"))
                self.subtotal = self.total_amount - self.gst_amount
                self.unit_price = self.subtotal
            else:
                divisor = Decimal("1.00") + (self.gst_rate / Decimal("100.00"))
                self.subtotal = (self.total_amount / divisor).quantize(Decimal("0.01"))
                self.gst_amount = (self.total_amount - self.subtotal).quantize(Decimal("0.01"))
                self.cgst_amount = (self.gst_amount / Decimal("2.00")).quantize(Decimal("0.01"))
                self.sgst_amount = (self.gst_amount - self.cgst_amount).quantize(Decimal("0.01"))
                self.unit_price = self.subtotal
        elif self.total_amount and self.total_amount > 0:
            self.amount = self.total_amount

        if self.gst_amount and (not self.gst or self.gst == 0):
            self.gst = self.gst_amount

        if not self.due_date:
            self.due_date = self.issued_on + timedelta(days=7)
        if self.status in {self.Status.PAID, "completed"} and not self.paid_on:
            self.paid_on = timezone.localdate()

        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.bill_number} - {self.company_name} ({self.store_name}) - ₹{self.amount}"



class Payment(TimeStampedModel):
    class Method(models.TextChoices):
        UPI = "upi", "UPI"
        PHONEPE = "phonepe", "PhonePe"
        GPAY = "gpay", "Google Pay"
        PAYTM = "paytm", "Paytm"
        BHIM = "bhim", "BHIM UPI"
        DEBIT_CARD = "debit_card", "Debit Card"
        CREDIT_CARD = "credit_card", "Credit Card"
        CARD = "card", "Card"
        NET_BANKING = "net_banking", "Net Banking"
        BANK_TRANSFER = "bank_transfer", "Bank Transfer"
        CASH = "cash", "Cash"

    class Status(models.TextChoices):
        UNPAID = "unpaid", "Unpaid"
        PENDING = "pending", "Pending"
        APPROVED = "approved", "Approved"
        PAID = "paid", "Paid"
        REJECTED = "rejected", "Rejected"
        REFUNDED = "refunded", "Refunded"
        # Backward-compatibility
        COMPLETED = "completed", "Completed"
        PENDING_APPROVAL = "pending_approval", "Pending Approval"
        FAILED = "failed", "Failed"

    reference = models.CharField(max_length=30, unique=True, blank=True)
    payment_id = models.CharField(max_length=30, unique=True, blank=True, null=True)
    invoice_number = models.CharField(max_length=30, blank=True)
    bill = models.ForeignKey(Bill, related_name="payments", on_delete=models.CASCADE)
    customer = models.ForeignKey(settings.AUTH_USER_MODEL, related_name="payments", on_delete=models.CASCADE)
    customer_name = models.CharField(max_length=150, blank=True)
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    method = models.CharField(max_length=30, choices=Method.choices, default=Method.UPI)
    upi_id = models.CharField(max_length=100, blank=True)
    transaction_id = models.CharField(max_length=60, unique=True, blank=True, null=True)
    status = models.CharField(max_length=25, choices=Status.choices, default=Status.PENDING)
    approved_by = models.CharField(max_length=150, blank=True)
    approved_at = models.DateTimeField(null=True, blank=True)
    rejection_reason = models.TextField(blank=True)
    refund_reason = models.TextField(blank=True)
    proof_url = models.CharField(max_length=500, blank=True)
    receipt_url = models.CharField(max_length=500, blank=True)
    paid_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ("-paid_at", "-id")

    def save(self, *args, **kwargs):
        if not self.reference:
            self.reference = generate_code(Payment, "reference", "PAY", width=5)
        if not self.payment_id:
            self.payment_id = self.reference

        if self.bill:
            if not self.invoice_number:
                self.invoice_number = getattr(self.bill, "invoice_number", "") or getattr(self.bill, "bill_number", "")
            if not self.customer_id:
                self.customer = self.bill.customer
            if not self.customer_name:
                self.customer_name = self.bill.customer_name or (self.customer.full_name if self.customer else "")

        if not self.transaction_id:
            import random
            random_digits = "".join(random.choices("0123456789", k=10))
            method_prefix = "UPI" if "upi" in str(self.method).lower() or self.upi_id else "TXN"
            self.transaction_id = f"TXN-{method_prefix}-{random_digits}"

        if not self.receipt_url and self.id:
            self.receipt_url = f"/api/payments/{self.id}/receipt/"

        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.payment_id or self.reference} - {self.customer_name} (₹{self.amount}) [{self.status}]"
