from rest_framework import serializers

from .models import Order, Product, SystemSetting


class ProductSerializer(serializers.ModelSerializer):
    created_by_email = serializers.EmailField(source='created_by.email', read_only=True)

    class Meta:
        model = Product
        fields = [
            'id',
            'name',
            'sku',
            'description',
            'price',
            'stock',
            'is_active',
            'created_by',
            'created_by_email',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'created_by', 'created_at', 'updated_at']


class OrderSerializer(serializers.ModelSerializer):
    customer_email = serializers.EmailField(source='customer.email', read_only=True)
    product_name = serializers.CharField(source='product.name', read_only=True)

    class Meta:
        model = Order
        fields = [
            'id',
            'customer',
            'customer_email',
            'product',
            'product_name',
            'quantity',
            'total_price',
            'status',
            'notes',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'customer', 'total_price', 'created_at', 'updated_at']

    def validate_quantity(self, value):
        if value < 1:
            raise serializers.ValidationError('Quantity must be at least 1.')
        return value

    def create(self, validated_data):
        product = validated_data['product']
        quantity = validated_data['quantity']
        validated_data['total_price'] = product.price * quantity
        return super().create(validated_data)

    def update(self, instance, validated_data):
        product = validated_data.get('product', instance.product)
        quantity = validated_data.get('quantity', instance.quantity)
        validated_data['total_price'] = product.price * quantity
        return super().update(instance, validated_data)


class SystemSettingSerializer(serializers.ModelSerializer):
    updated_by_email = serializers.EmailField(source='updated_by.email', read_only=True)

    class Meta:
        model = SystemSetting
        fields = ['id', 'key', 'value', 'description', 'updated_by', 'updated_by_email', 'updated_at']
        read_only_fields = ['id', 'updated_by', 'updated_at']