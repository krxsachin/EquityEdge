from decimal import Decimal

from django.conf import settings
from django.db import models


class TimeStampedModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class MarketStock(TimeStampedModel):
    class Recommendation(models.TextChoices):
        BUY = "Buy", "Buy"
        HOLD = "Hold", "Hold"
        SELL = "Sell", "Sell"

    class Status(models.TextChoices):
        ACTIVE = "Active", "Active"
        PAUSED = "Paused", "Paused"
        HALTED = "Halted", "Halted"

    symbol = models.CharField(max_length=20, unique=True)
    name = models.CharField(max_length=255)
    sector = models.CharField(max_length=120, blank=True)
    current_price = models.DecimalField(max_digits=12, decimal_places=2)
    change_percent = models.DecimalField(max_digits=7, decimal_places=2, default=Decimal("0.00"))
    recommendation = models.CharField(max_length=10, choices=Recommendation.choices, blank=True)
    volume = models.PositiveBigIntegerField(default=0)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.ACTIVE)
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        related_name="market_stocks_updated",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )

    class Meta:
        ordering = ("symbol",)

    def save(self, *args, **kwargs):
        self.symbol = self.symbol.upper()
        super().save(*args, **kwargs)

    @property
    def volume_display(self):
        if self.volume >= 1_000_000_000:
            value = f"{self.volume / 1_000_000_000:.1f}".rstrip("0").rstrip(".")
            return f"{value}B"
        if self.volume >= 1_000_000:
            value = f"{self.volume / 1_000_000:.1f}".rstrip("0").rstrip(".")
            return f"{value}M"
        if self.volume >= 1_000:
            value = f"{self.volume / 1_000:.1f}".rstrip("0").rstrip(".")
            return f"{value}K"
        return str(self.volume)

    def __str__(self):
        return f"{self.symbol} - {self.name}"


class Portfolio(TimeStampedModel):
    customer = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        related_name="portfolio",
        on_delete=models.CASCADE,
    )

    class Meta:
        ordering = ("customer__full_name",)

    def __str__(self):
        return f"{self.customer.full_name} Portfolio"


class Holding(TimeStampedModel):
    portfolio = models.ForeignKey(Portfolio, related_name="holdings", on_delete=models.CASCADE)
    stock = models.ForeignKey(MarketStock, related_name="holdings", on_delete=models.CASCADE)
    shares = models.PositiveIntegerField()
    avg_price = models.DecimalField(max_digits=12, decimal_places=2)

    class Meta:
        ordering = ("stock__symbol",)
        constraints = [
            models.UniqueConstraint(fields=("portfolio", "stock"), name="unique_portfolio_stock"),
        ]

    @property
    def current_price(self):
        return self.stock.current_price

    @property
    def market_value(self):
        return self.current_price * self.shares

    @property
    def total_cost(self):
        return self.avg_price * self.shares

    @property
    def pnl(self):
        return self.market_value - self.total_cost

    def __str__(self):
        return f"{self.portfolio.customer.full_name} - {self.stock.symbol}"


class PredictionHistory(TimeStampedModel):
    stock = models.ForeignKey(MarketStock, related_name="predictions", on_delete=models.CASCADE, null=True, blank=True)
    symbol = models.CharField(max_length=20, db_index=True)
    as_of_date = models.DateField(null=True, blank=True)
    current_price = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    predicted_price = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    expected_return_pct = models.DecimalField(max_digits=7, decimal_places=2, default=Decimal("0.00"))
    trend = models.CharField(max_length=10, default="UP")
    signal = models.CharField(max_length=10, default="HOLD")
    recommendation = models.CharField(max_length=10, default="Hold")
    confidence = models.DecimalField(max_digits=6, decimal_places=4, default=Decimal("0.0000"))
    indicators = models.JSONField(default=dict, blank=True)
    future_predictions = models.JSONField(default=list, blank=True)
    details = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ("-created_at",)

    def __str__(self):
        return f"{self.symbol} - {self.signal} ({self.created_at})"
