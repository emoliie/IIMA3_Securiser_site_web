import requests
from django.conf import settings

import logging

logger = logging.getLogger(__name__)


class ShopifyGraphQLService:
    """
    Service pour interagir avec l'API GraphQL Shopify
    Pour gérer les produits, inventaire, commandes, etc.
    """

    def __init__(self):
        self.store_name = settings.SHOPIFY_STORE_NAME
        self.access_token = settings.SHOPIFY_ADMIN_ACCESS_TOKEN
        self.api_version = settings.SHOPIFY_API_VERSION
        self.graphql_url = f"https://{self.store_name}.myshopify.com/admin/api/{self.api_version}/graphql.json"

    def _make_query(self, query, variables=None):
        """
        Exécute une requête GraphQL
        """
        headers = {
            "Content-Type": "application/json",
            "X-Shopify-Access-Token": self.access_token,
        }

        payload = {"query": query}
        if variables:
            payload["variables"] = variables

        try:
            response = requests.post(
                self.graphql_url, json=payload, headers=headers, timeout=10
            )

            # Rate limiting
            if response.status_code == 429:
                return {
                    "error": "Trop de requêtes. Réessayez dans quelques secondes",
                    "status_code": 429,
                }

            # Erreur HTTP
            if response.status_code >= 400:
                return {
                    "error": f"Erreur Shopify: {response.status_code}",
                    "status_code": response.status_code,
                    "details": response.text,
                }

            result = response.json()

            # Vérifier les erreurs GraphQL
            if "errors" in result:
                return {
                    "error": "Erreur GraphQL",
                    "status_code": 400,
                    "details": result["errors"],
                }

            return {
                "data": result.get("data"),
                "status_code": response.status_code,
            }

        except requests.exceptions.Timeout:
            return {
                "error": "Timeout lors de la connexion à Shopify",
                "status_code": 504,
            }
        except Exception as e:
            logger.exception("Erreur lors de la requête GraphQL Shopify")
            return {"error": f"Erreur: {str(e)}", "status_code": 500}

    def test_connection(self):
        """
        Teste la connexion en récupérant les infos de la boutique
        """
        query = """
        query {
            shop {
                name
                email
                currencyCode
                primaryDomain {
                    url
                }
            }
        }
        """
        return self._make_query(query)

    def get_products(self, limit=50):
        """
        Récupère la liste des produits
        """
        query = """
        query getProducts($first: Int!) {
            products(first: $first) {
                edges {
                    node {
                        id
                        title
                        descriptionHtml
                        variants(first: 1) {
                            edges {
                                node {
                                    id
                                    price
                                    sku
                                }
                            }
                        }
                        createdAt
                        updatedAt
                    }
                }
                pageInfo {
                    hasNextPage
                    hasPreviousPage
                }
            }
        }
        """
        variables = {"first": limit}
        return self._make_query(query, variables)

    def get_product(self, product_gid):
        """
        Récupère un produit spécifique par son GID (Global ID)
        Format: gid://shopify/Product/123456789
        """
        query = """
        query getProduct($id: ID!) {
            product(id: $id) {
                id
                title
                descriptionHtml
                variants(first: 10) {
                    edges {
                        node {
                            id
                            price
                            sku
                            inventoryQuantity
                        }
                    }
                }
                createdAt
                updatedAt
            }
        }
        """
        variables = {"id": product_gid}
        return self._make_query(query, variables)

    def create_product(self, product_data):
        """
        Crée un nouveau produit

        Exemple de product_data:
        {
            "title": "Mon Produit",
            "descriptionHtml": "<strong>Description</strong>",
            "vendor": "Ma Boutique",
            "productType": "Accessoire",
            "variants": [
                {
                    "price": "29.99",
                    "sku": "SKU-001",
                    "inventoryQuantities": {
                        "availableQuantity": 10,
                        "locationId": "gid://shopify/Location/123"
                    }
                }
            ]
        }
        """
        mutation = """
        mutation createProduct($input: ProductInput!) {
            productCreate(input: $input) {
                product {
                    id
                    title
                    descriptionHtml
                    variants(first: 1) {
                        edges {
                            node {
                                id
                                price
                                sku
                            }
                        }
                    }
                }
                userErrors {
                    field
                    message
                }
            }
        }
        """
        variables = {"input": product_data}
        result = self._make_query(mutation, variables)

        # Vérifier les erreurs utilisateur
        if result.get("data") and result["data"].get("productCreate"):
            user_errors = result["data"]["productCreate"].get("userErrors", [])
            if user_errors:
                return {
                    "error": "Erreur lors de la création du produit",
                    "status_code": 400,
                    "details": user_errors,
                }

        return result

    def update_product(self, product_gid, product_data):
        """
        Met à jour un produit existant
        """
        mutation = """
        mutation updateProduct($input: ProductInput!) {
            productUpdate(input: $input) {
                product {
                    id
                    title
                    descriptionHtml
                }
                userErrors {
                    field
                    message
                }
            }
        }
        """
        product_data["id"] = product_gid
        variables = {"input": product_data}
        result = self._make_query(mutation, variables)

        # Vérifier les erreurs utilisateur
        if result.get("data") and result["data"].get("productUpdate"):
            user_errors = result["data"]["productUpdate"].get("userErrors", [])
            if user_errors:
                return {
                    "error": "Erreur lors de la mise à jour du produit",
                    "status_code": 400,
                    "details": user_errors,
                }

        return result

    def delete_product(self, product_gid):
        """
        Supprime un produit
        """
        mutation = """
        mutation deleteProduct($input: ProductDeleteInput!) {
            productDelete(input: $input) {
                deletedProductId
                userErrors {
                    field
                    message
                }
            }
        }
        """
        variables = {"input": {"id": product_gid}}
        result = self._make_query(mutation, variables)

        # Vérifier les erreurs utilisateur
        if result.get("data") and result["data"].get("productDelete"):
            user_errors = result["data"]["productDelete"].get("userErrors", [])
            if user_errors:
                return {
                    "error": "Erreur lors de la suppression du produit",
                    "status_code": 400,
                    "details": user_errors,
                }

        return result

    def get_product_count(self):
        """
        Récupère le nombre total de produits
        """
        query = """
        query {
            productsCount {
                count
            }
        }
        """
        return self._make_query(query)

    @staticmethod
    def extract_numeric_id(gid):
        """
        Extrait l'ID numérique d'un GID Shopify
        gid://shopify/Product/123456789 -> 123456789
        """
        if not gid:
            return None
        return gid.split("/")[-1]

    @staticmethod
    def create_gid(resource_type, numeric_id):
        """
        Crée un GID Shopify à partir d'un ID numérique
        Product, 123456789 -> gid://shopify/Product/123456789
        """
        return f"gid://shopify/{resource_type}/{numeric_id}"

    def update_product_variant(self, variant_gid, variant_data):
        """
        Met à jour une variante de produit

        Args:
            variant_gid: GID de la variante (ex: "gid://shopify/ProductVariant/123")
            variant_data: dict avec les champs à mettre à jour (price, sku, etc.)
        """
        mutation = """
        mutation updateProductVariant($input: ProductVariantInput!) {
            productVariantUpdate(input: $input) {
                productVariant {
                    id
                    price
                    sku
                }
                userErrors {
                    field
                    message
                }
            }
        }
        """

        variant_data["id"] = variant_gid
        variables = {"input": variant_data}
        result = self._make_query(mutation, variables)

        if result.get("data") and result["data"].get("productVariantUpdate"):
            user_errors = result["data"]["productVariantUpdate"].get("userErrors", [])
            if user_errors:
                return {
                    "error": "Erreur lors de la mise à jour de la variante",
                    "status_code": 400,
                    "details": user_errors,
                }

        return result
