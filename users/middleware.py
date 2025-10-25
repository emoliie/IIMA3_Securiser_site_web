from rest_framework.permissions import BasePermission
from rest_framework.exceptions import PermissionDenied


class IsAuthenticatedCustom(BasePermission):
    """
    Permission personnalisée qui vérifie que request.user existe
    """

    def has_permission(self, request, view):
        return request.user is not None


class CanGetMyUser(BasePermission):
    def has_permission(self, request, view):
        if not hasattr(request, "user") or request.user is None:
            return False

        if not hasattr(request.user, "role") or request.user.role is None:
            raise PermissionDenied("Aucun rôle assginé à cet utilisateur")

        if not request.user.role.can_get_my_user:
            raise PermissionDenied(
                f"Votre rôle ({request.user.role.name}) ne vous autorise pas à accéder à vos informations"
            )

        return True


class CanGetUsers(BasePermission):
    def has_permission(self, request, view):
        if not hasattr(request, "user") or request.user is None:
            return False

        if not hasattr(request.user, "role") or request.user.role is None:
            raise PermissionDenied("Aucun rôle assginé à cet utilisateur")

        if not request.user.role.can_get_users:
            raise PermissionDenied(
                f"Votre rôle ({request.user.role.name}) ne vous autorise pas à lister les utilisateurs"
            )

        return True


class CanPostProductImage(BasePermission):
    """
    Permission pour publier des images de produits (feature PREMIUM)
    """

    def has_permission(self, request, view):
        if not hasattr(request, "user") or request.user is None:
            return False

        if not hasattr(request.user, "role") or request.user.role is None:
            raise PermissionDenied("Aucun rôle assigné à cet utilisateur")

        if not request.user.role.can_post_product_image:
            raise PermissionDenied(
                f"Votre rôle ({request.user.role.name}) ne permet pas de publier des images. "
                f"Passez au plan PREMIUM pour débloquer cette fonctionnalité."
            )

        return True


class CanGetBestsellers(BasePermission):
    """
    Permission pour accéder aux bestsellers (feature PREMIUM)
    """

    def has_permission(self, request, view):
        if not hasattr(request, "user") or request.user is None:
            return False

        if not hasattr(request.user, "role") or request.user.role is None:
            raise PermissionDenied("Aucun rôle assigné à cet utilisateur")

        if not request.user.role.can_get_bestsellers:
            raise PermissionDenied(
                f"Votre rôle ({request.user.role.name}) ne permet pas d'accéder aux bestsellers. "
                f"Passez au plan PREMIUM pour débloquer cette fonctionnalité."
            )

        return True
