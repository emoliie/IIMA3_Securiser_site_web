from rest_framework import serializers
from .models import Product
from users.serializers import UserSerializer


class ProductSerializer(serializers.ModelSerializer):
    created_by = UserSerializer(read_only=True)
    created_by_id = serializers.IntegerField(write_only=True, required=False)

    class Meta:
        model = Product
        fields = [
            "id",
            "shopify_id",
            "title",
            "description",
            "price",
            "image_url",
            "created_by",
            "created_by_id",
            "sales_count",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["sales_count", "created_at", "updated_at"]
