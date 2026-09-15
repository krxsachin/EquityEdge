from django.conf import settings
from django.db import models


class TimeStampedModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class Store(TimeStampedModel):
    class Status(models.TextChoices):
        ACTIVE = "Active", "Active"
        MAINTENANCE = "Maintenance", "Maintenance"
        INACTIVE = "Inactive", "Inactive"

    store_id = models.CharField(max_length=50, unique=True, blank=True, null=True)
    name = models.CharField(max_length=255, unique=True)
    owner = models.CharField(max_length=255, blank=True, default="")
    email = models.EmailField(max_length=255, blank=True, null=True)
    phone = models.CharField(max_length=30, blank=True, null=True)
    location = models.CharField(max_length=255)
    address = models.TextField(blank=True, default="")
    manager = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        related_name="managed_stores",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.ACTIVE)

    class Meta:
        ordering = ("name", "id")

    def __str__(self):
        return f"{self.name} ({self.store_id or self.id})"

    def save(self, *args, **kwargs):
        if not self.store_id:
            count = Store.objects.count() + 1
            candidate = f"STR-{count:03d}"
            while Store.objects.filter(store_id=candidate).exists():
                count += 1
                candidate = f"STR-{count:03d}"
            self.store_id = candidate
        if not self.owner and self.manager:
            self.owner = getattr(self.manager, "full_name", "") or getattr(self.manager, "name", "")
        if self.phone:
            self.phone = str(self.phone).strip() or None
        if self.email:
            self.email = str(self.email).strip().lower() or None
        if not self.address and self.location:
            self.address = self.location
        super().save(*args, **kwargs)


class CustomerProfile(TimeStampedModel):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, related_name="customer_profile", on_delete=models.CASCADE)
    store = models.ForeignKey(Store, related_name="customers", on_delete=models.SET_NULL, null=True, blank=True)
    address = models.TextField(blank=True)
    loyalty_points = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ("user__full_name", "id")

    def __str__(self):
        return self.user.full_name
