from rest_framework.authentication import BaseAuthentication
from rest_framework.exceptions import AuthenticationFailed
from django.utils import timezone
from .models import ApiKey
from users.auth import JWTAuthorizer
import re


class ApiKeyAuthentication(BaseAuthentication):
    """
    Authentification par clé API via le header x-api-key
    """

    def authenticate(self, request):
        api_key = request.META.get("HTTP_X_API_KEY")

        if not api_key:
            return None
        
        api_key = re.sub(r"X-API-Key ", "", api_key)

        key_hash = ApiKey.hash_key(api_key)

        try:
            api_key_obj = ApiKey.objects.get(key_hash=key_hash, is_active=True)

            api_key_obj.last_used_at = timezone.now()
            api_key_obj.save(update_fields=["last_used_at"])

            return (api_key_obj.user, api_key_obj)

        except ApiKey.DoesNotExist:
            raise AuthenticationFailed("Clé API invalide ou inactive")

    def authenticate_header(self, request):
        return "X-API-Key"


class CombinedAuthentication(BaseAuthentication):
    """
    Authentification combinée supportant JWT (Authorization) et API Key (x-api-key)
    """

    def authenticate(self, request):
        jwt_auth = JWTAuthorizer()
        try:
            jwt_result = jwt_auth.authenticate(request)
            if jwt_result:
                return jwt_result
        except Exception:
            pass

        api_key = request.META.get("HTTP_X_API_KEY")
        if api_key:
            api_key_auth = ApiKeyAuthentication()
            return api_key_auth.authenticate(request)

        return None

    def authenticate_header(self, request):
        return "Bearer ou X-API-Key"
