from rest_framework.permissions import BasePermission
from rest_framework.exceptions import PermissionDenied


class CanManageApiKeys(BasePermission):
    """
    Vérifie que l'utilisateur peut gérer les clés API
    Les BAN n'ont pas accès
    """

    def has_permission(self, request, view):
        if not hasattr(request, "user") or request.user is None:
            return False

        if not hasattr(request.user, "role") or request.user.role is None:
            raise PermissionDenied("Aucun rôle assigné à cet utilisateur")

        if request.user.role.name == "BAN":
            raise PermissionDenied(
                "Votre rôle ne vous autorise pas à gérer les clés API"
            )

        return True


class IsApiKeyOwner(BasePermission):
    """
    Vérifie que l'utilisateur est le propriétaire de la clé API
    """

    def has_object_permission(self, request, view, obj):
        return obj.user.id == request.user.id
