from rest_framework import serializers

from .models import Product


class ProductSerializer(serializers.ModelSerializer):
    id = serializers.CharField(read_only=True)
    created_by = serializers.CharField(source="created_by_id", read_only=True, allow_null=True)
    created_by_name = serializers.CharField(source="created_by.full_name", read_only=True)
    stock_quantity = serializers.SerializerMethodField()
    reorder_level = serializers.SerializerMethodField()
    price = serializers.SerializerMethodField()
    stock = serializers.SerializerMethodField()
    status = serializers.SerializerMethodField()

    class Meta:
        model = Product
        fields = (
            "id",
            "sku",
            "name",
            "category",
            "description",
            "unit_price",
            "price",
            "quality_status",
            "is_active",
            "stock_quantity",
            "stock",
            "reorder_level",
            "status",
            "created_by",
            "created_by_name",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "sku", "created_by", "created_by_name", "created_at", "updated_at", "stock_quantity", "reorder_level")

    def get_stock_quantity(self, obj):
        stock = getattr(obj, "stock", None)
        return stock.quantity if stock else 0

    def get_reorder_level(self, obj):
        stock = getattr(obj, "stock", None)
        return stock.reorder_level if stock else 0

    def get_price(self, obj):
        return f"₹{obj.unit_price:,.2f}"

    def get_stock(self, obj):
        return self.get_stock_quantity(obj)

    def get_status(self, obj):
        quantity = self.get_stock_quantity(obj)
        if quantity == 0:
            return "Out of Stock"
        if quantity <= 250:
            return "Low Stock"
        return "In Stock"


class ProductQualitySerializer(serializers.ModelSerializer):
    class Meta:
        model = Product
        fields = ("quality_status",)
