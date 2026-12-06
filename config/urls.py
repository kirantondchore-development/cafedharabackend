from django.contrib import admin
from django.http import JsonResponse
from django.urls import include, path
from rest_framework.authtoken.views import obtain_auth_token

from inventory.auth_views import RegisterView


def health(request):
    return JsonResponse({"ok": True})


urlpatterns = [
    path("health/", health),
    path("admin/", admin.site.urls),
    path("api/auth/login/", obtain_auth_token),
    path("api/auth/register/", RegisterView.as_view()),
    path("api/", include("inventory.urls")),
]
