import hmac
import hashlib
import base64
from django.conf import settings


class ShopifyHMACValidator:
    """
    Valide la signature HMAC des webhooks Shopify
    """

    @staticmethod
    def verify_webhook(data, hmac_header):
        """
        Vérifie que le webhook provient bien de Shopify

        Args:
            data: Le corps brut de la requête (bytes)
            hmac_header: La valeur du header X-Shopify-Hmac-Sha256

        Returns:
            bool: True si la signature est valide
        """
        if not hmac_header:
            return False

        secret = settings.SHOPIFY_WEBHOOK_SECRET

        computed_hmac = base64.b64encode(
            hmac.new(secret.encode("utf-8"), data, hashlib.sha256).digest()
        ).decode("utf-8")

        return hmac.compare_digest(computed_hmac, hmac_header)

    @staticmethod
    def verify_webhook_alternative(data, hmac_header):
        """
        Méthode alternative de vérification (si la première ne fonctionne pas)
        Certains webhooks utilisent une signature différente
        """
        if not hmac_header:
            return False

        secret = settings.SHOPIFY_WEBHOOK_SECRET

        computed_hmac = hmac.new(
            secret.encode("utf-8"), data, hashlib.sha256
        ).hexdigest()

        return hmac.compare_digest(computed_hmac, hmac_header)
