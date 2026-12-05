from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import ItemViewSet, ReportView

router = DefaultRouter()
router.register("items", ItemViewSet, basename="item")

urlpatterns = [
    path("report/", ReportView.as_view()),
    path("", include(router.urls)),
]
