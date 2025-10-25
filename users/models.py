from django.db import models
from django.utils import timezone


class Role(models.Model):
    name = models.CharField(max_length=50, unique=True)
    can_post_login = models.BooleanField(default=True)
    can_get_my_user = models.BooleanField(default=True)
    can_get_users = models.BooleanField(default=True)
    can_post_products = models.BooleanField(default=False)
    can_post_product_image = models.BooleanField(default=False)
    can_get_bestsellers = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "roles"

    def __str__(self):
        return self.name


class User(models.Model):
    username = models.CharField(max_length=150, unique=True)
    email = models.EmailField(unique=True)
    password = models.CharField(max_length=255)
    password_changed_at = models.DateTimeField(default=timezone.now)
    role = models.ForeignKey(
        Role,
        on_delete=models.PROTECT,
        related_name="users",
        null=True,
        blank=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "users"

    def __str__(self):
        return self.username

    @property
    def is_authenticated(self):
        """
        Toujours True pour un utilisateur authentifié
        """
        return True

    @property
    def is_anonymous(self):
        """
        Toujours False pour un utilisateur authentifié
        """
        return False
