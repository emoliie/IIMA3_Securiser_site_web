import hmac
import hashlib
import base64
import json
import os
from dotenv import load_dotenv

load_dotenv()

SECRET = os.environ.get("SHOPIFY_WEBHOOK_SECRET")

payload_dict = {
    "id": 123456789,
    "order_number": 1001,
    "email": "customer@example.com",
    "total_price": "99.99",
    "currency": "EUR",
    "line_items": [
        {"product_id": 6, "quantity": 2, "name": "Mascara", "price": "29.99"},
        {"product_id": 7, "quantity": 1, "name": "Rouge à lèvres", "price": "19.99"},
    ],
}

payload_json = json.dumps(payload_dict, separators=(",", ":"))

signature = base64.b64encode(
    hmac.new(
        SECRET.encode("utf-8"), payload_json.encode("utf-8"), hashlib.sha256
    ).digest()
).decode("utf-8")

curl_command = f"""curl --location 'http://localhost:8000/webhooks/shopify-sales' \\
--header 'Content-Type: application/json' \\
--header 'X-Shopify-Hmac-Sha256: {signature}' \\
--header 'X-Shopify-Topic: orders/create' \\
--header 'X-Shopify-Shop-Domain: luminaskintest.myshopify.com' \\
--data-raw '{payload_json}'"""
print(curl_command)
