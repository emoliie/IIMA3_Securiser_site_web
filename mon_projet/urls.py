from django.contrib import admin
from django.urls import path, include
from . import views
from users import views as users_views
from products import views as products_views
from api_keys import views as api_views
from webhooks import views as webhooks_views

urlpatterns = [
    path("admin/", admin.site.urls),
    
    path("health/", views.health, name="health"),
    path("register", users_views.register, name="register"),
    path("login", users_views.login, name="login"),
    path("my-user", users_views.get_user, name="get_user"),
    path("users", users_views.get_users, name="get_users"),
    path("change-password", users_views.change_password, name="change-password"),
    path("test", views.test_shopify_admin_connection, name="test_shopify"),
    path("products", products_views.get_products, name="get_products"),
    path("my-products", products_views.get_my_products, name="get_my_products"),
    path("products/create", products_views.create_product, name="create_product"),
    path("products/my-bestsellers", products_views.get_my_bestsellers, name="get_my_bestsellers"),
    path("api-keys/", api_views.list_api_keys, name="api_keys_list"),
    path("api-keys/create", api_views.create_api_key, name="api_keys_create"),
    path(
        "api-keys/<int:key_id>/delete/", api_views.delete_api_key, name="api_key_delete"
    ),
    path(
        "webhooks/shopify-sales",
        webhooks_views.shopify_sales_webhook,
        name="shopify_sales",
    ),
    path("webhooks/test", webhooks_views.webhook_test, name="webhook_test"),
]
