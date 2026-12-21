import re
from decimal import Decimal, InvalidOperation

from django.db import transaction
from django.db.models import Q, Sum
from django.db.models.functions import TruncMonth
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Item, UsageLog
from .serializers import ItemSerializer


def to_decimal(value, field="value"):
    try:
        d = Decimal(str(value))
    except (InvalidOperation, ValueError):
        raise ValueError(f"{field} must be a number.")
    if d.is_nan() or d.is_infinite():
        raise ValueError(f"{field} must be a number.")
    return d


class ItemViewSet(viewsets.ModelViewSet):
    queryset = Item.objects.all()
    serializer_class = ItemSerializer
    http_method_names = ["get", "post", "patch", "delete", "head", "options"]

    def _bad(self, msg):
        return Response({"detail": msg}, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=True, methods=["post"])
    def use(self, request, pk=None):
        """Log usage: increases 'used' and writes a dated log row for the monthly report."""
        try:
            qty = to_decimal(request.data.get("quantity"), "quantity")
        except ValueError as e:
            return self._bad(str(e))
        if qty <= 0:
            return self._bad("Quantity must be greater than 0.")
        with transaction.atomic():
            item = Item.objects.select_for_update().get(pk=pk)
            item.used += qty
            if item.actual is not None:
                item.actual = max(Decimal("0"), item.actual - qty)
            item.save()
            UsageLog.objects.create(item=item, quantity=qty)
        return Response(self.get_serializer(item).data)

    @action(detail=True, methods=["post"])
    def adjust(self, request, pk=None):
        """Quick + / - buttons. delta > 0 = stock in (not usage). delta < 0 = stock out (counted as usage)."""
        try:
            delta = to_decimal(request.data.get("delta"), "delta").quantize(Decimal("0.01"))
        except ValueError as e:
            return self._bad(str(e))
        if delta == 0:
            return self._bad("delta cannot be 0.")
        with transaction.atomic():
            item = Item.objects.select_for_update().get(pk=pk)
            if delta > 0:
                item.used -= delta  # may go above full stock, e.g. 10 L -> 10.5 L
                if item.actual is not None:
                    item.actual += delta
            else:
                qty = min(-delta, item.current)
                if qty <= 0:
                    return self._bad("Already empty.")
                item.used += qty
                if item.actual is not None:
                    item.actual = max(Decimal("0"), item.actual - qty)
                UsageLog.objects.create(item=item, quantity=qty)
            item.save()
        return Response(self.get_serializer(item).data)

    @action(detail=True, methods=["post"])
    def count(self, request, pk=None):
        """Set the actual counted quantity (compare with system remaining)."""
        try:
            actual = to_decimal(request.data.get("actual"), "actual")
        except ValueError as e:
            return self._bad(str(e))
        if actual < 0:
            return self._bad("Actual cannot be negative.")
        item = self.get_object()
        item.actual = actual
        item.save()
        return Response(self.get_serializer(item).data)

    @action(detail=True, methods=["post"])
    def refill(self, request, pk=None):
        """Mark as refilled to full stock."""
        item = self.get_object()
        item.used = 0
        item.actual = None
        item.save()
        return Response(self.get_serializer(item).data)


class ReportView(APIView):
    """GET /api/report/?month=YYYY-MM -> usage and cost per item for that month."""

    def get(self, request):
        today = timezone.localdate()
        month = request.query_params.get("month") or today.strftime("%Y-%m")
        if not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", month):
            return Response({"detail": "month must look like 2026-11"}, status=400)
        year, mon = int(month[:4]), int(month[5:])

        flt = Q(logs__date__year=year, logs__date__month=mon)
        qs = Item.objects.annotate(qty=Sum("logs__quantity", filter=flt)).filter(qty__gt=0)
        rows = []
        for i in qs:
            rows.append({
                "id": i.id, "name": i.name, "category": i.category, "unit": i.unit,
                "quantity": float(i.qty), "pack_size": float(i.pack_size), "price": float(i.price),
                "cost": float(i.qty / i.pack_size * i.price),
            })
        rows.sort(key=lambda r: r["quantity"], reverse=True)

        months = {today.strftime("%Y-%m")}
        for m in UsageLog.objects.annotate(m=TruncMonth("date")).values_list("m", flat=True).distinct():
            months.add(m.strftime("%Y-%m"))

        return Response({
            "month": month,
            "months": sorted(months, reverse=True),
            "total_cost": sum(r["cost"] for r in rows),
            "rows": rows,
        })
