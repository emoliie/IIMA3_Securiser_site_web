from rest_framework.authentication import BaseAuthentication
from rest_framework.exceptions import AuthenticationFailed
from django.conf import settings
import jwt as pyjwt
from .models import User
from datetime import datetime
from django.utils import timezone


class JWTAuthorizer(BaseAuthentication):
    """
    Authorizer personnalisé pour identifier l'utilisateur via le token JWT
    """

    def authenticate(self, request):
        auth_header = request.headers.get("Authorization", "")

        if not auth_header:
            return None

        if not auth_header.startswith("Bearer "):
            raise AuthenticationFailed(
                "Format invalide. Utilisez: Authorization: Bearer <token>"
            )

        token = auth_header.split(" ")[1]

        try:
            decoded = pyjwt.decode(token, settings.SECRET_KEY, algorithms=["HS256"])

            user_id = decoded.get("user_id")
            if not user_id:
                raise AuthenticationFailed("user_id manquant dans le token")

            try:
                user = User.objects.get(id=user_id)
            except User.DoesNotExist:
                raise AuthenticationFailed("Utilisateur non trouvé")

            token_issued_at = decoded.get("iat")
            if token_issued_at:
                token_datetime = timezone.make_aware(
                    datetime.fromtimestamp(token_issued_at)
                )

                if user.password_changed_at > token_datetime:
                    raise AuthenticationFailed(
                        "Mot de passe modifié. Veuillez vous reconnecter"
                    )

            return (user, decoded)

        except pyjwt.ExpiredSignatureError:
            raise AuthenticationFailed("Token expiré. Veuillez vous reconnecter")
        except pyjwt.InvalidTokenError:
            raise AuthenticationFailed("Token invalide")
        except Exception as e:
            raise AuthenticationFailed(f"Erreur d'authentification: {str(e)}")
