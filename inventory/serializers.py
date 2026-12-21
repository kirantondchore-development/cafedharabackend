from rest_framework import serializers

from .models import Item


class ItemSerializer(serializers.ModelSerializer):
    system_remaining = serializers.FloatField(read_only=True)
    current = serializers.FloatField(read_only=True)
    status = serializers.CharField(read_only=True)

    class Meta:
        model = Item
        fields = [
            "id", "name", "category", "unit", "pack_size", "step", "full_stock", "refill_level", "price",
            "used", "actual", "system_remaining", "current", "status",
        ]
        read_only_fields = ["used", "actual"]

    def validate_full_stock(self, v):
        if v <= 0:
            raise serializers.ValidationError("Full stock must be greater than 0.")
        return v

    def validate_pack_size(self, v):
        if v <= 0:
            raise serializers.ValidationError("Pack size must be greater than 0.")
        return v

    def validate_step(self, v):
        if v <= 0:
            raise serializers.ValidationError("Step must be greater than 0.")
        return v

    def validate_name(self, v):
        v = v.strip()
        if not v:
            raise serializers.ValidationError("Name is required.")
        return v
