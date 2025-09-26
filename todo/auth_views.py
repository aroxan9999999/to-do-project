# todo/auth_views.py
from django.contrib.auth import get_user_model
from rest_framework import status, serializers
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny
from rest_framework.authtoken.models import Token
from rest_framework.authtoken.views import ObtainAuthToken
from drf_spectacular.utils import extend_schema, OpenApiResponse

User = get_user_model()

class RegisterRequestSerializer(serializers.Serializer):
    username = serializers.CharField(min_length=3, max_length=150)
    password = serializers.CharField(min_length=6, write_only=True)
    email = serializers.EmailField(required=False, allow_blank=True)

class TokenResponseSerializer(serializers.Serializer):
    token = serializers.CharField()

class AuthTokenRequestSerializer(serializers.Serializer):
    username = serializers.CharField()
    password = serializers.CharField(write_only=True)

class RegisterView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(
        tags=["auth"],
        summary="Регистрация пользователя",
        description="Создаёт нового пользователя и возвращает токен авторизации.",
        request=RegisterRequestSerializer,
        responses={201: TokenResponseSerializer, 400: OpenApiResponse(description="Ошибка валидации")},
    )
    def post(self, request):
        s = RegisterRequestSerializer(data=request.data)
        s.is_valid(raise_exception=True)

        if User.objects.filter(username=s.validated_data["username"]).exists():
            return Response({"detail": "Username already taken"}, status=status.HTTP_400_BAD_REQUEST)

        user = User.objects.create_user(
            username=s.validated_data["username"],
            password=s.validated_data["password"],
            email=s.validated_data.get("email", ""),
        )
        token, _ = Token.objects.get_or_create(user=user)
        return Response({"token": token.key}, status=status.HTTP_201_CREATED)

@extend_schema(
    tags=["auth"],
    summary="Получение токена по логину/паролю",
    description="Возвращает токен при валидных `username` и `password`.",
    request=AuthTokenRequestSerializer,
    responses={200: TokenResponseSerializer, 400: OpenApiResponse(description="Неверные данные")},
)
class ObtainAuthTokenDocumented(ObtainAuthToken):
    pass
