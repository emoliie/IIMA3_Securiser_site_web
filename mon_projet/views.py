from django.http import JsonResponse

from rest_framework import status
from rest_framework.decorators import (
    api_view,
    authentication_classes,
    permission_classes,
)
from rest_framework.response import Response

from users.auth import JWTAuthorizer
from users.middleware import IsAuthenticatedCustom
from .shopify_graphql_service import ShopifyGraphQLService


def health(request):
    return JsonResponse({"test": "Hello World"})


@api_view(["GET"])
@authentication_classes([JWTAuthorizer])
@permission_classes([IsAuthenticatedCustom])
def test_shopify_admin_connection(request):
    """
    Teste la connexion à l'API GraphQL Shopify
    """
    try:
        shopify = ShopifyGraphQLService()
        result = shopify.test_connection()

        if "error" in result:
            return Response(
                {
                    "status": "error",
                    "message": "Échec de la connexion à Shopify GraphQL API",
                    "error": result["error"],
                    "details": result.get("details"),
                },
                status=result.get("status_code", 400),
            )

        shop_data = result.get("data", {}).get("shop", {})

        return Response(
            {
                "status": "success",
                "message": "Connexion Shopify GraphQL API établie",
                "shop": {
                    "name": shop_data.get("name"),
                    "email": shop_data.get("email"),
                    "currency": shop_data.get("currencyCode"),
                    "domain": shop_data.get("primaryDomain", {}).get("url"),
                },
            },
            status=status.HTTP_200_OK,
        )

    except Exception as e:
        return Response(
            {"status": "error", "error": str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )
