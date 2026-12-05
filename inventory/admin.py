from django.contrib import admin

from .models import Item, UsageLog


@admin.register(Item)
class ItemAdmin(admin.ModelAdmin):
    list_display = ("name", "category", "unit", "full_stock", "used", "actual", "price")
    list_filter = ("category",)
    search_fields = ("name",)


@admin.register(UsageLog)
class UsageLogAdmin(admin.ModelAdmin):
    list_display = ("item", "quantity", "date")
    list_filter = ("date",)
