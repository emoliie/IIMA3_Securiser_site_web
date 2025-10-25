from rest_framework import status
from rest_framework.decorators import (
    api_view,
    authentication_classes,
    permission_classes,
)
from rest_framework.response import Response
from decimal import Decimal, InvalidOperation
import logging
import requests

from users.middleware import IsAuthenticatedCustom, CanGetBestsellers
from .models import Product
from .serializers import ProductSerializer
from .middleware import CanPostProduct

# from mon_projet.shopify_graphql_service import ShopifyGraphQLService
from api_keys.auth import CombinedAuthentication
from django.conf import settings

logger = logging.getLogger(__name__)


@api_view(["GET"])
@authentication_classes([CombinedAuthentication])
@permission_classes([IsAuthenticatedCustom])
def get_products(request):
    """
    GET: Liste tous les produits
    """
    try:
        products = Product.objects.select_related(
            "created_by", "created_by__role"
        ).all()

        serializer = ProductSerializer(products, many=True)

        return Response(
            {"products": serializer.data, "count": products.count()},
            status=status.HTTP_200_OK,
        )

    except Exception as e:
        return Response(
            {"error": str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )


@api_view(["GET"])
@authentication_classes([CombinedAuthentication])
@permission_classes([IsAuthenticatedCustom])
def get_my_products(request):
    """
    GET: Liste tous les produits d'un utilisateur
    """
    try:
        products = Product.objects.select_related(
            "created_by", "created_by__role"
        ).filter(created_by=request.user)
        serializer = ProductSerializer(products, many=True)

        return Response(
            {"products": serializer.data, "count": products.count()},
            status=status.HTTP_200_OK,
        )

    except Exception as e:
        return Response(
            {"error": str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )


@api_view(["GET"])
@authentication_classes([CombinedAuthentication])
@permission_classes([IsAuthenticatedCustom, CanGetBestsellers])
def get_my_bestsellers(request):
    """
    GET: Liste les produits de l'utilisateur triés par nombre de ventes
    Feature PREMIUM uniquement
    """
    try:
        # Récupérer les produits triés par sales_count décroissant
        bestsellers = (
            Product.objects.select_related("created_by", "created_by__role")
            .filter(created_by=request.user)
            .order_by("-sales_count", "-created_at")
        )  # Tri par ventes puis date

        serializer = ProductSerializer(bestsellers, many=True)

        # Statistiques supplémentaires
        total_sales = sum(product.sales_count for product in bestsellers)

        return Response(
            {
                "bestsellers": serializer.data,
                "count": bestsellers.count(),
                "total_sales": total_sales,
                "message": "🌟 Feature PREMIUM - Vos bestsellers",
            },
            status=status.HTTP_200_OK,
        )

    except Exception as e:
        return Response(
            {"error": str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )


@api_view(["POST"])
@authentication_classes([CombinedAuthentication])
@permission_classes([IsAuthenticatedCustom, CanPostProduct])
def create_product(request):
    """
    Crée un produit sur Shopify via l'API REST (plus simple pour les variants)
    puis l'enregistre en base de données
    """
    try:
        title = request.data.get("title")
        if not title:
            return Response(
                {"error": "Le titre est requis"}, status=status.HTTP_400_BAD_REQUEST
            )

        price = request.data.get("price", "0")
        try:
            price_decimal = Decimal(str(price))
            if price_decimal < 0:
                return Response(
                    {"error": "Le prix ne peut pas être négatif"},
                    status=status.HTTP_400_BAD_REQUEST,
                )
        except (ValueError, InvalidOperation):
            return Response(
                {"error": f"Prix invalide: {price}"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        image_url = request.data.get("image_url")
        has_premium = (
            hasattr(request.user, "role")
            and request.user.role
            and request.user.role.can_post_product_image
        )

        if image_url and not has_premium:
            return Response(
                {
                    "error": "L'ajout d'images nécessite un compte PREMIUM",
                    "upgrade_required": True,
                },
                status=status.HTTP_403_FORBIDDEN,
            )

        product_data = {
            "product": {
                "title": title,
                "body_html": request.data.get("description", ""),
                "vendor": request.data.get("vendor", "LuminaSkinTest"),
                "product_type": request.data.get("product_type", "Général"),
                "variants": [
                    {
                        "price": str(price_decimal),
                        "sku": request.data.get("sku", ""),
                    }
                ],
            }
        }

        if image_url and has_premium:
            product_data["product"]["images"] = [{"src": image_url}]
            logger.info(f"🌟 Image ajoutée (PREMIUM): {image_url}")

        logger.info(f"Création produit via API REST: {title} - Prix: {price_decimal}€")

        rest_url = f"https://{settings.SHOPIFY_STORE_NAME}.myshopify.com/admin/api/{settings.SHOPIFY_API_VERSION}/products.json"
        headers = {
            "Content-Type": "application/json",
            "X-Shopify-Access-Token": settings.SHOPIFY_ADMIN_ACCESS_TOKEN,
        }

        try:
            response = requests.post(
                rest_url, json=product_data, headers=headers, timeout=10
            )

            if response.status_code == 429:
                return Response(
                    {"error": "Trop de requêtes. Réessayez dans quelques secondes"},
                    status=status.HTTP_429_TOO_MANY_REQUESTS,
                )

            if response.status_code >= 400:
                logger.error(f"Erreur Shopify REST API: {response.status_code}")
                logger.error(f"Réponse: {response.text}")
                return Response(
                    {
                        "error": f"Erreur Shopify: {response.status_code}",
                        "details": response.text,
                    },
                    status=response.status_code,
                )

            result = response.json()
            shopify_product = result.get("product", {})

            if not shopify_product:
                logger.error("Aucun produit retourné par Shopify")
                return Response(
                    {"error": "Aucun produit retourné par Shopify"},
                    status=status.HTTP_500_INTERNAL_SERVER_ERROR,
                )

            shopify_id = str(shopify_product.get("id", ""))
            product_title = shopify_product.get("title", "")
            product_description = shopify_product.get("body_html", "")

            variants = shopify_product.get("variants", [])
            final_price = "0"

            if variants:
                final_price = variants[0].get("price", "0")
                logger.info(
                    f"✅ Produit créé sur Shopify: ID={shopify_id}, Prix={final_price}€"
                )

            shopify_image_url = None
            images = shopify_product.get("images", [])
            if images:
                shopify_image_url = images[0].get("src", None)
                logger.info(f"🌟 Image récupérée: {shopify_image_url}")

        except requests.exceptions.Timeout:
            return Response(
                {"error": "Timeout lors de la connexion à Shopify"},
                status=status.HTTP_504_GATEWAY_TIMEOUT,
            )
        except requests.exceptions.RequestException as e:
            logger.exception("Erreur requête Shopify")
            return Response(
                {"error": f"Erreur de connexion: {str(e)}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        try:
            product = Product.objects.create(
                shopify_id=shopify_id,
                title=product_title,
                description=product_description,
                price=Decimal(final_price),
                image_url=shopify_image_url,
                created_by=request.user,
            )

            logger.info(
                f"✅ Produit enregistré en base: "
                f"ID={product.id}, Shopify ID={shopify_id}, Prix={product.price}€"
            )

            response_data = {
                "message": "Produit créé avec succès",
                "product": ProductSerializer(product).data,
            }

            if shopify_image_url and has_premium:
                response_data["premium_feature"] = "Image ajoutée avec succès 🌟"

            return Response(response_data, status=status.HTTP_201_CREATED)

        except Exception as db_error:
            logger.exception("Erreur création en base")
            return Response(
                {
                    "error": f"Produit créé sur Shopify mais erreur en base: {str(db_error)}",
                    "shopify_product_id": shopify_id,
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

    except Exception as e:
        logger.exception("Erreur inattendue")
        return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
