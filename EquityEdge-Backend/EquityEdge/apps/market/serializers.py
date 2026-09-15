from decimal import Decimal

from rest_framework import serializers

from apps.products.models import Product

from .models import Holding, MarketStock, Portfolio

CHART_COLORS = ["#2dd4bf", "#0ea5e9", "#22c55e", "#f59e0b", "#f97316", "#ef4444"]


class MarketStockReadSerializer(serializers.ModelSerializer):
    price = serializers.DecimalField(source="current_price", max_digits=12, decimal_places=2, read_only=True)
    change = serializers.DecimalField(source="change_percent", max_digits=7, decimal_places=2, read_only=True)
    volume = serializers.CharField(source="volume_display", read_only=True)
    exchange = serializers.SerializerMethodField()

    class Meta:
        model = MarketStock
        fields = (
            "symbol",
            "name",
            "price",
            "change",
            "sector",
            "recommendation",
            "volume",
            "status",
            "current_price",
            "change_percent",
            "exchange",
        )
        read_only_fields = fields

    def get_exchange(self, obj):
        if obj.symbol.endswith(".BO") or obj.symbol.endswith(".BSE"):
            return "BSE"
        return "NSE"


class MarketStockWriteSerializer(serializers.ModelSerializer):
    class Meta:
        model = MarketStock
        fields = (
            "symbol",
            "name",
            "sector",
            "current_price",
            "change_percent",
            "recommendation",
            "volume",
            "status",
        )


class MarketProductSerializer(serializers.ModelSerializer):
    id = serializers.CharField(read_only=True)
    price = serializers.SerializerMethodField()
    stock = serializers.SerializerMethodField()
    status = serializers.SerializerMethodField()

    class Meta:
        model = Product
        fields = ("id", "name", "category", "price", "stock", "status", "quality_status", "sku")
        read_only_fields = fields

    def get_price(self, obj):
        return f"₹{obj.unit_price:,.2f}"

    def get_stock(self, obj):
        stock = getattr(obj, "stock", None)
        return stock.quantity if stock else 0

    def get_status(self, obj):
        stock = getattr(obj, "stock", None)
        quantity = stock.quantity if stock else 0
        if quantity == 0:
            return "Out of Stock"
        if quantity <= 250:
            return "Low Stock"
        return "In Stock"


class HoldingSerializer(serializers.ModelSerializer):
    avgPrice = serializers.DecimalField(source="avg_price", max_digits=12, decimal_places=2, read_only=True)
    currentPrice = serializers.DecimalField(source="stock.current_price", max_digits=12, decimal_places=2, read_only=True)
    allocation = serializers.SerializerMethodField()
    exchange = serializers.SerializerMethodField()

    class Meta:
        model = Holding
        fields = ("symbol", "name", "shares", "avgPrice", "currentPrice", "allocation", "exchange")
        read_only_fields = fields

    symbol = serializers.CharField(source="stock.symbol", read_only=True)
    name = serializers.CharField(source="stock.name", read_only=True)

    def get_exchange(self, obj):
        if obj.stock and (obj.stock.symbol.endswith(".BO") or obj.stock.symbol.endswith(".BSE")):
            return "BSE"
        return "NSE"

    def get_allocation(self, obj):
        portfolio_total = Decimal(self.context.get("portfolio_total", "0"))
        if portfolio_total == 0:
            return Decimal("0.00")
        return round((obj.market_value / portfolio_total) * 100, 2)


class PortfolioSerializer(serializers.ModelSerializer):
    customer = serializers.SerializerMethodField()
    holdings = serializers.SerializerMethodField()
    totalValue = serializers.SerializerMethodField()
    totalCost = serializers.SerializerMethodField()
    totalPnl = serializers.SerializerMethodField()
    pnlPercent = serializers.SerializerMethodField()
    segments = serializers.SerializerMethodField()

    class Meta:
        model = Portfolio
        fields = ("customer", "holdings", "totalValue", "totalCost", "totalPnl", "pnlPercent", "segments", "updated_at")
        read_only_fields = fields

    def get_customer(self, obj):
        return {
            "id": str(obj.customer_id),
            "name": obj.customer.full_name,
            "email": obj.customer.email,
        }

    def get_totalValue(self, obj):
        return sum((holding.market_value for holding in obj.holdings.all()), Decimal("0.00"))

    def get_totalCost(self, obj):
        return sum((holding.total_cost for holding in obj.holdings.all()), Decimal("0.00"))

    def get_totalPnl(self, obj):
        return self.get_totalValue(obj) - self.get_totalCost(obj)

    def get_pnlPercent(self, obj):
        total_cost = self.get_totalCost(obj)
        if total_cost == 0:
            return Decimal("0.00")
        return round((self.get_totalPnl(obj) / total_cost) * 100, 2)

    def get_holdings(self, obj):
        total_value = self.get_totalValue(obj)
        serializer = HoldingSerializer(
            obj.holdings.select_related("stock").all(),
            many=True,
            context={**self.context, "portfolio_total": total_value},
        )
        return serializer.data

    def get_segments(self, obj):
        total_value = self.get_totalValue(obj)
        segments = []
        for index, holding in enumerate(obj.holdings.select_related("stock").all()):
            allocation = Decimal("0.00") if total_value == 0 else round((holding.market_value / total_value) * 100, 2)
            segments.append(
                {
                    "label": holding.stock.symbol,
                    "value": allocation,
                    "color": CHART_COLORS[index % len(CHART_COLORS)],
                }
            )
        return segments
