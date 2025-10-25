from products.models import Product
from .models import WebhookLog
import logging

logger = logging.getLogger(__name__)


class OrderProcessor:
    """
    Traite les webhooks de commandes Shopify
    """

    @staticmethod
    def process_order_created(payload):
        """
        Traite une nouvelle commande et incrémente les sales_count

        Args:
            payload: dict - Le payload du webhook Shopify

        Returns:
            dict: Résultat du traitement avec les produits mis à jour
        """
        try:
            order_id = payload.get("id")
            line_items = payload.get("line_items", [])

            if not line_items:
                return {
                    "success": False,
                    "error": "Aucun produit dans la commande",
                    "order_id": order_id,
                }

            updated_products = []
            errors = []

            for item in line_items:
                try:
                    # Extraire l'ID du produit Shopify
                    product_id = item.get("product_id")
                    quantity = item.get("quantity", 1)

                    if not product_id:
                        errors.append(f"Produit sans ID: {item.get('name', 'Inconnu')}")
                        continue

                    # Trouver le produit dans la base de données
                    try:
                        product = Product.objects.get(shopify_id=str(product_id))

                        # Incrémenter le compteur de ventes
                        product.sales_count += quantity
                        product.save()

                        updated_products.append(
                            {
                                "id": product.id,
                                "shopify_id": product.shopify_id,
                                "title": product.title,
                                "quantity": quantity,
                                "new_sales_count": product.sales_count,
                            }
                        )

                        logger.info(
                            f"Produit {product.shopify_id} mis à jour: "
                            f"+{quantity} vente(s), total: {product.sales_count}"
                        )

                    except Product.DoesNotExist:
                        error_msg = (
                            f"Produit Shopify ID {product_id} non trouvé en base"
                        )
                        errors.append(error_msg)
                        logger.warning(error_msg)
                        continue

                except Exception as item_error:
                    error_msg = f"Erreur traitement item: {str(item_error)}"
                    errors.append(error_msg)
                    logger.error(error_msg)

            return {
                "success": True,
                "order_id": order_id,
                "updated_products": updated_products,
                "errors": errors if errors else None,
                "total_items": len(line_items),
                "updated_count": len(updated_products),
            }

        except Exception as e:
            logger.exception("Erreur lors du traitement de la commande")
            return {"success": False, "error": str(e), "order_id": payload.get("id")}

    @staticmethod
    def get_order_summary(payload):
        """
        Extrait un résumé de la commande pour les logs
        """
        return {
            "order_id": payload.get("id"),
            "order_number": payload.get("order_number"),
            "total_price": payload.get("total_price"),
            "currency": payload.get("currency"),
            "customer_email": payload.get("email"),
            "items_count": len(payload.get("line_items", [])),
        }
