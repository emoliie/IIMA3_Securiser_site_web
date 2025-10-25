from rest_framework import serializers
from .models import ApiKey
from users.models import User


class ApiKeyCreateSerializer(serializers.ModelSerializer):
    name = serializers.CharField(max_length=100, required=True)

    class Meta:
        model = ApiKey
        fields = ["name"]

    def validate_name(self, value):
        """Vérifier l'unicité du nom pour cet utilisateur"""
        user = self.context.get("user")
        if ApiKey.objects.filter(user=user, name=value).exists():
            raise serializers.ValidationError("Une clé API avec ce nom existe déjà")
        return value

    def create(self, validated_data):
        user = self.context["user"]

        raw_key = ApiKey.generate_key()
        key_hash = ApiKey.hash_key(raw_key)

        api_key_instance = ApiKey.objects.create(
            user=user, name=validated_data["name"], key_hash=key_hash
        )

        api_key_instance.key = raw_key

        return api_key_instance


class ApiKeyListSerializer(serializers.ModelSerializer):
    class Meta:
        model = ApiKey
        fields = ["id", "name", "is_active", "created_at", "last_used_at"]
        read_only_fields = fields
