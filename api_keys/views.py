from rest_framework import status
from rest_framework.decorators import (
    api_view,
    authentication_classes,
    permission_classes,
)
from rest_framework.response import Response
from api_keys.auth import CombinedAuthentication
from users.middleware import IsAuthenticatedCustom
from users.models import User
from .models import ApiKey
from .serializers import ApiKeyCreateSerializer, ApiKeyListSerializer
from api_keys.middleware import CanManageApiKeys, IsApiKeyOwner


@api_view(["POST"])
@authentication_classes([CombinedAuthentication])
@permission_classes([IsAuthenticatedCustom, CanManageApiKeys])
def create_api_key(request):
    """Créer une nouvelle clé API"""
    try:
        user = request.user

        if not isinstance(user, User):
            try:
                user = User.objects.get(id=user.id)
            except Exception as e:
                return Response(
                    {"error": f"Impossible de récupérer l'utilisateur: {str(e)}"},
                    status=status.HTTP_400_BAD_REQUEST,
                )

        serializer = ApiKeyCreateSerializer(data=request.data, context={"user": user})

        if serializer.is_valid():
            api_key_instance = serializer.save()

            return Response(
                {
                    "id": api_key_instance.id,
                    "name": api_key_instance.name,
                    "api_key": api_key_instance.key,
                    "created_at": api_key_instance.created_at,
                    "message": "⚠️ Sauvegardez cette clé maintenant, elle ne sera plus visible",
                },
                status=status.HTTP_201_CREATED,
            )

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    except Exception as e:
        print(f"Erreur dans create_api_key: {str(e)}")
        import traceback

        traceback.print_exc()

        return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(["GET"])
@authentication_classes([CombinedAuthentication])
@permission_classes([IsAuthenticatedCustom, CanManageApiKeys])
def list_api_keys(request):
    """Lister toutes les clés API de l'utilisateur"""
    try:
        user = request.user

        if not isinstance(user, User):
            user = User.objects.get(id=user.id)

        api_keys = ApiKey.objects.filter(user=user).order_by("-created_at")
        serializer = ApiKeyListSerializer(api_keys, many=True)

        return Response(
            {"api_keys": serializer.data, "count": api_keys.count()},
            status=status.HTTP_200_OK,
        )

    except Exception as e:
        return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(["DELETE"])
@authentication_classes([CombinedAuthentication])
@permission_classes([IsAuthenticatedCustom, CanManageApiKeys])
def delete_api_key(request, key_id):
    """Supprimer une clé API (uniquement si on en est propriétaire)"""
    try:
        user = request.user

        if not isinstance(user, User):
            user = User.objects.get(id=user.id)

        try:
            api_key = ApiKey.objects.get(id=key_id, user=user)
        except ApiKey.DoesNotExist:
            return Response(
                {"error": "Clé API introuvable ou vous n'avez pas les droits"},
                status=status.HTTP_404_NOT_FOUND,
            )

        permission = IsApiKeyOwner()
        if not permission.has_object_permission(request, None, api_key):
            return Response(
                {"error": "Vous n'êtes pas autorisé à supprimer cette clé API"},
                status=status.HTTP_403_FORBIDDEN,
            )

        api_key.delete()

        return Response(
            {"message": "Clé API supprimée avec succès"}, status=status.HTTP_200_OK
        )

    except Exception as e:
        return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
