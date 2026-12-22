import math

from django.conf import settings
from django.contrib.auth import get_user_model
from rest_framework import permissions, status
from rest_framework.exceptions import PermissionDenied, Throttled
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken
from drf_spectacular.utils import OpenApiResponse, extend_schema

from .serializers import (
    AuthResponseSerializer,
    EmailTokenSerializer,
    LogoutSerializer,
    MessageSerializer,
    PasswordChangeSerializer,
    RegisterSerializer,
    UserSerializer,
)
from .throttles import AuthEmailThrottle, AuthIPThrottle

User = get_user_model()


class PublicAuthView(APIView):
    permission_classes = (permissions.AllowAny,)
    throttle_classes = (AuthIPThrottle, AuthEmailThrottle)

    def throttled(self, request, wait):
        minutes = math.ceil((wait or 60) / 60)
        raise Throttled(detail=f"Muitas tentativas. Tente de novo em {minutes} min.")


class RegisterView(PublicAuthView):

    @extend_schema(request=RegisterSerializer, responses={201: AuthResponseSerializer})
    def post(self, request):
        allowed = settings.SIGNUP_ALLOWED_EMAILS
        if allowed is not None and str(request.data.get("email", "")).strip().lower() not in allowed:
            raise PermissionDenied("O cadastro é só para convidados. Peça acesso ao responsável pelo app.")
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        refresh = RefreshToken.for_user(user)
        return Response({
            "user": UserSerializer(user).data,
            "access": str(refresh.access_token),
            "refresh": str(refresh),
        }, status=status.HTTP_201_CREATED)


class EmailLoginView(PublicAuthView):

    @extend_schema(request=EmailTokenSerializer, responses=AuthResponseSerializer)
    def post(self, request):
        serializer = EmailTokenSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        user = serializer.validated_data["user"]
        refresh = RefreshToken.for_user(user)
        return Response({
            "user": UserSerializer(user).data,
            "access": str(refresh.access_token),
            "refresh": str(refresh),
        })


class ProfileView(APIView):
    @extend_schema(responses=UserSerializer)
    def get(self, request):
        return Response(UserSerializer(request.user).data)

    @extend_schema(request=UserSerializer, responses=UserSerializer)
    def patch(self, request):
        serializer = UserSerializer(request.user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)


class PasswordChangeView(APIView):
    @extend_schema(request=PasswordChangeSerializer, responses=MessageSerializer)
    def post(self, request):
        serializer = PasswordChangeSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response({"detail": "Senha alterada com sucesso."})


class LogoutView(APIView):
    @extend_schema(request=LogoutSerializer, responses={204: OpenApiResponse(description="Logout realizado")})
    def post(self, request):
        refresh_token = request.data.get("refresh")
        if not refresh_token:
            return Response({"detail": "O refresh token é obrigatório."}, status=status.HTTP_400_BAD_REQUEST)
        try:
            RefreshToken(refresh_token).blacklist()
        except Exception:
            return Response({"detail": "Refresh token inválido."}, status=status.HTTP_400_BAD_REQUEST)
        return Response(status=status.HTTP_204_NO_CONTENT)
