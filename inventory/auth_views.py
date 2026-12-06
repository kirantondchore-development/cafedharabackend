import hmac
import os
import re

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from rest_framework.authtoken.models import Token
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView


class RegisterView(APIView):
    """POST /api/auth/register/  {username, password, code}

    Anyone with the cafe's SIGNUP_CODE (set in the Render environment) can create a login.
    If SIGNUP_CODE is not set, sign-up is closed.
    """

    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "register"

    def post(self, request):
        expected = os.environ.get("SIGNUP_CODE", "")
        if not expected:
            return Response({"detail": "Sign-up is closed. Ask the owner for an account."}, status=403)

        code = str(request.data.get("code", ""))
        if not hmac.compare_digest(code.encode(), expected.encode()):
            return Response({"detail": "Wrong access code."}, status=403)

        username = str(request.data.get("username", "")).strip()
        password = str(request.data.get("password", ""))

        if not re.fullmatch(r"[A-Za-z0-9_.-]{3,30}", username):
            return Response(
                {"detail": "Username must be 3-30 characters: letters, numbers, dot, dash or underscore."},
                status=400,
            )
        User = get_user_model()
        if User.objects.filter(username__iexact=username).exists():
            return Response({"detail": "That username is already taken."}, status=400)
        try:
            validate_password(password)
        except ValidationError as e:
            return Response({"detail": " ".join(e.messages)}, status=400)

        user = User.objects.create_user(username=username, password=password)
        token, _ = Token.objects.get_or_create(user=user)
        return Response({"token": token.key}, status=201)
