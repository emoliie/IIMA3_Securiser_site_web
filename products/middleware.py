from rest_framework.permissions import BasePermission
from rest_framework.exceptions import PermissionDenied

class CanPostProduct(BasePermission):
    """
    Seuls les ADMIN et USER peuvent poster un produit
    """

    def has_permission(self, request, view):
        if not hasattr(request, "user") or request.user is None:
            return False

        if not hasattr(request.user, "role") or request.user.role is None:
            raise PermissionDenied("Aucun rôle assigné à cet utilisateur")

        if request.user.role.name == "BAN":
            raise PermissionDenied(
                "Votre rôle ne vous autorise pas à poster un produit"
            )

        return True
