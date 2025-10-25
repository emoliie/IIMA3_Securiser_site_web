from rest_framework import status
from rest_framework.decorators import (
    api_view,
    permission_classes,
    authentication_classes,
)
from rest_framework.response import Response
from rest_framework.permissions import AllowAny
from rest_framework_simplejwt.tokens import RefreshToken
from django.contrib.auth.hashers import check_password, make_password
from django.utils import timezone

from .models import User, Role
from .serializers import UserSerializer, RegisterSerializer, LoginSerializer
from .auth import JWTAuthorizer
from .middleware import IsAuthenticatedCustom, CanGetMyUser, CanGetUsers
from .utils import LoginRateLimiter
from api_keys.auth import CombinedAuthentication


@api_view(["POST"])
@permission_classes([AllowAny])
def register(request):
    """
    Inscription d'un nouvel utilisateur avec rôle USER par défaut
    """
    serializer = RegisterSerializer(data=request.data)

    if serializer.is_valid():
        user = serializer.save()
        user.role = Role.objects.get(name="USER")
        user.save()

        return Response(
            {
                "message": "Utilisateur créé avec succès",
                "user": UserSerializer(user).data,
            },
            status=status.HTTP_201_CREATED,
        )

    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(["POST"])
@permission_classes([AllowAny])
def login(request):
    """
    Connexion et génération du token JWT
    Rate limited: 1 tentative toutes les 5 secondes
    """
    serializer = LoginSerializer(data=request.data)

    if not serializer.is_valid():
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    email = serializer.validated_data["email"]
    password = serializer.validated_data["password"]

    try:
        LoginRateLimiter.check_rate_limit(email)
    except Exception as e:
        return Response(
            {
                "error": str(e.detail) if hasattr(e, "detail") else str(e),
                "retry_after": e.wait if hasattr(e, "wait") else None,
            },
            status=status.HTTP_429_TOO_MANY_REQUESTS,
        )

    try:
        user = User.objects.select_related("role").get(email=email)
    except User.DoesNotExist:
        return Response(
            {"error": "Email ou mot de passe incorrect"},
            status=status.HTTP_401_UNAUTHORIZED,
        )

    if not user.role:
        return Response(
            {"error": "Aucun rôle assigné à cet utilisateur"},
            status=status.HTTP_403_FORBIDDEN,
        )

    if not user.role.can_post_login:
        return Response(
            {
                "error": f"Votre rôle ({user.role.name}) ne vous autorise pas à vous connecter"
            },
            status=status.HTTP_403_FORBIDDEN,
        )

    if not check_password(password, user.password):
        return Response(
            {"error": "Email ou mot de passe incorrect"},
            status=status.HTTP_401_UNAUTHORIZED,
        )

    refresh = RefreshToken()
    refresh["user_id"] = user.id
    refresh["email"] = user.email
    refresh["username"] = user.username

    return Response(
        {
            "message": "Connexion réussie",
            "token": str(refresh.access_token),
            "user": UserSerializer(user).data,
        },
        status=status.HTTP_200_OK,
    )


@api_view(["GET"])
@authentication_classes([CombinedAuthentication])
@permission_classes([IsAuthenticatedCustom, CanGetMyUser])
def get_user(request):
    """
    Retourne les informations de l'utilisateur connecté
    """
    try:
        user = request.user
        serializer = UserSerializer(user)

        return Response({"user": serializer.data}, status=status.HTTP_200_OK)

    except Exception as e:
        return Response(
            {"error": str(e), "type": type(e).__name__},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )


@api_view(["GET"])
@authentication_classes([CombinedAuthentication])
@permission_classes([IsAuthenticatedCustom, CanGetUsers])
def get_users(request):
    """
    Retourne la liste de tous les utilisateurs
    Réservé aux utilisateurs avec la permission can_get_users
    """
    try:
        users = User.objects.select_related("role").all()
        serializer = UserSerializer(users, many=True)

        return Response(
            {"users": serializer.data, "count": users.count()},
            status=status.HTTP_200_OK,
        )

    except Exception as e:
        return Response(
            {"error": str(e), "type": type(e).__name__},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )


@api_view(["PUT"])
@authentication_classes([CombinedAuthentication])
@permission_classes([IsAuthenticatedCustom, CanGetMyUser])
def change_password(request):
    """
    Change le mot de passe de l'utilisateur connecté
    """
    try:
        user = request.user

        old_password = request.data.get("old_password")
        new_password = request.data.get("new_password")

        if not old_password or not new_password:
            return Response(
                {"error": "old_password et new_password sont requis"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not check_password(old_password, user.password):
            return Response(
                {"error": "Ancien mot de passe incorrect"},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        user.password = make_password(new_password)
        user.password_changed_at = timezone.now()
        user.save()

        return Response(
            {
                "message": "Mot de passe changé avec succès. Veuillez vous reconnecter",
            },
            status=status.HTTP_200_OK,
        )

    except Exception as e:
        return Response(
            {"error": str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )
