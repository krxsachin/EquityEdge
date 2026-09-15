from django.conf import settings
from django.db import models


def generate_code(model, field_name: str, prefix: str, width: int = 4) -> str:
    latest_value = (
        model.objects.filter(**{f"{field_name}__startswith": f"{prefix}-"})
        .order_by(f"-{field_name}")
        .values_list(field_name, flat=True)
        .first()
    )
    if not latest_value:
        return f"{prefix}-{1:0{width}d}"

    try:
        last_number = int(str(latest_value).split("-")[-1])
    except (TypeError, ValueError):
        last_number = model.objects.count()
    return f"{prefix}-{last_number + 1:0{width}d}"


class TimeStampedModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class Product(TimeStampedModel):
    class QualityStatus(models.TextChoices):
        APPROVED = "approved", "Approved"
        REVIEW = "review", "Needs Review"
        FLAGGED = "flagged", "Flagged"

    sku = models.CharField(max_length=20, unique=True, blank=True)
    name = models.CharField(max_length=255)
    category = models.CharField(max_length=120)
    description = models.TextField(blank=True)
    unit_price = models.DecimalField(max_digits=12, decimal_places=2)
    quality_status = models.CharField(max_length=20, choices=QualityStatus.choices, default=QualityStatus.APPROVED)
    is_active = models.BooleanField(default=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        related_name="products_created",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )

    class Meta:
        ordering = ("name", "id")

    def save(self, *args, **kwargs):
        if not self.sku:
            self.sku = generate_code(Product, "sku", "PRD")
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.sku} - {self.name}"
