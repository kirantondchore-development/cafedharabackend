from decimal import Decimal

from django.db import models
from django.utils import timezone


class Item(models.Model):
    CATEGORY_CHOICES = [
        ("frozen", "Frozen items"),
        ("kirana", "Kirana items"),
        ("disposable", "Use & throw items"),
    ]

    name = models.CharField(max_length=120)
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES)
    unit = models.CharField(max_length=20, default="pcs")
    full_stock = models.DecimalField(max_digits=12, decimal_places=2)
    refill_level = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    pack_size = models.DecimalField(max_digits=12, decimal_places=3, default=1)  # e.g. 2.5 (kg per packet)
    step = models.DecimalField(max_digits=12, decimal_places=3, default=Decimal("0.5"))  # amount added/removed by the + / - buttons
    price = models.DecimalField(max_digits=12, decimal_places=2, default=0)  # INR per PACK (per unit when pack_size = 1)
    used = models.DecimalField(max_digits=12, decimal_places=2, default=0)  # used since last refill
    actual = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)  # manual count
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["category", "name"]

    def __str__(self):
        return self.name

    @property
    def system_remaining(self):
        return max(Decimal("0"), self.full_stock - self.used)

    @property
    def current(self):
        return self.system_remaining if self.actual is None else self.actual

    @property
    def status(self):
        q = self.current
        if q <= 0 or q <= self.refill_level:
            return "red"  # out of stock / refill
        if q >= self.full_stock:
            return "green"  # full
        return "yellow"  # in use


class UsageLog(models.Model):
    item = models.ForeignKey(Item, related_name="logs", on_delete=models.CASCADE)
    quantity = models.DecimalField(max_digits=12, decimal_places=2)
    date = models.DateField(default=timezone.localdate)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-date", "-id"]
