from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework import status
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
import json
import logging

from .shopify_hmac import ShopifyHMACValidator
from .order_processor import OrderProcessor
from .models import WebhookLog

logger = logging.getLogger(__name__)


@csrf_exempt
@api_view(["POST"])
@permission_classes([AllowAny])  # Pas d'auth JWT, sécurisé par HMAC
def shopify_sales_webhook(request):
    """
    Endpoint pour recevoir les webhooks Shopify lors de la création d'une commande
    Sécurisé par validation HMAC
    """

    raw_body = request.body
    hmac_header = request.headers.get("X-Shopify-Hmac-Sha256", "")
    shopify_topic = request.headers.get("X-Shopify-Topic", "")
    shopify_shop_domain = request.headers.get("X-Shopify-Shop-Domain", "")

    logger.info(f"Webhook reçu: {shopify_topic} de {shopify_shop_domain}")

    is_valid = ShopifyHMACValidator.verify_webhook(raw_body, hmac_header)

    if not is_valid:
        logger.warning(f"Signature HMAC invalide pour webhook {shopify_topic}")

        WebhookLog.objects.create(
            webhook_type="orders/create",
            shopify_topic=shopify_topic,
            payload={},
            status="invalid_signature",
            error_message="Signature HMAC invalide",
            signature_valid=False,
        )

        return Response(
            {"error": "Signature invalide"}, status=status.HTTP_401_UNAUTHORIZED
        )

    try:
        payload = json.loads(raw_body.decode("utf-8"))
    except json.JSONDecodeError as e:
        logger.error(f"Erreur parsing JSON: {str(e)}")

        WebhookLog.objects.create(
            webhook_type="orders/create",
            shopify_topic=shopify_topic,
            payload={},
            status="failed",
            error_message=f"Erreur parsing JSON: {str(e)}",
            signature_valid=True,
        )

        return Response({"error": "JSON invalide"}, status=status.HTTP_400_BAD_REQUEST)

    try:
        result = OrderProcessor.process_order_created(payload)

        webhook_log = WebhookLog.objects.create(
            webhook_type="orders/create",
            shopify_topic=shopify_topic,
            payload=payload,
            status="success" if result.get("success") else "failed",
            error_message=result.get("error"),
            signature_valid=True,
        )

        if result.get("success"):
            logger.info(
                f"Commande {result.get('order_id')} traitée: "
                f"{result.get('updated_count')}/{result.get('total_items')} produits mis à jour"
            )

            return Response(
                {
                    "message": "Webhook traité avec succès",
                    "result": {
                        "order_id": result.get("order_id"),
                        "updated_products": result.get("updated_products"),
                        "errors": result.get("errors"),
                    },
                },
                status=status.HTTP_200_OK,
            )
        else:
            logger.error(f"Échec traitement commande: {result.get('error')}")

            return Response(
                {"message": "Erreur lors du traitement", "error": result.get("error")},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

    except Exception as e:
        logger.exception("Erreur inattendue lors du traitement du webhook")

        WebhookLog.objects.create(
            webhook_type="orders/create",
            shopify_topic=shopify_topic,
            payload=payload,
            status="failed",
            error_message=str(e),
            signature_valid=True,
        )

        return Response(
            {"error": f"Erreur serveur: {str(e)}"},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )


@api_view(["GET"])
@permission_classes([AllowAny])
def webhook_test(request):
    """
    Endpoint de test pour vérifier que le serveur est accessible
    """
    return Response(
        {
            "message": "Webhook endpoint opérationnel",
            "timestamp": request.headers.get("Date", "N/A"),
        },
        status=status.HTTP_200_OK,
    )
