from rest_framework import serializers

from apps.products.models import Product

from .models import Stock, StockMovement


class StockSerializer(serializers.ModelSerializer):
    id = serializers.CharField(read_only=True)
    product_name = serializers.CharField(source="product.name", read_only=True)
    product_sku = serializers.CharField(source="product.sku", read_only=True)
    category = serializers.CharField(source="product.category", read_only=True)
    updated_by = serializers.CharField(source="updated_by_id", read_only=True, allow_null=True)
    updated_by_name = serializers.CharField(source="updated_by.full_name", read_only=True)
    is_low_stock = serializers.BooleanField(read_only=True)
    product = serializers.PrimaryKeyRelatedField(queryset=Product.objects.filter(is_active=True), pk_field=serializers.CharField())

    class Meta:
        model = Stock
        fields = (
            "id",
            "product",
            "product_sku",
            "product_name",
            "category",
            "quantity",
            "reorder_level",
            "location",
            "status",
            "is_low_stock",
            "updated_by",
            "updated_by_name",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "product_sku", "product_name", "category", "is_low_stock", "updated_by", "updated_by_name", "created_at", "updated_at")


class StockUpdateSerializer(serializers.Serializer):
    quantity = serializers.IntegerField(min_value=0)
    notes = serializers.CharField(required=False, allow_blank=True, max_length=255)


class StockMovementSerializer(serializers.ModelSerializer):
    id = serializers.CharField(read_only=True)
    stock = serializers.CharField(source="stock_id", read_only=True)
    product_name = serializers.CharField(source="stock.product.name", read_only=True)
    product_sku = serializers.CharField(source="stock.product.sku", read_only=True)
    updated_by = serializers.CharField(source="updated_by_id", read_only=True, allow_null=True)
    updated_by_name = serializers.CharField(source="updated_by.full_name", read_only=True)

    class Meta:
        model = StockMovement
        fields = (
            "id",
            "stock",
            "product_sku",
            "product_name",
            "movement_type",
            "previous_quantity",
            "quantity_change",
            "new_quantity",
            "notes",
            "updated_by",
            "updated_by_name",
            "created_at",
        )
        read_only_fields = fields
