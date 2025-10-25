# api_keys/models.py
import hashlib
import secrets
from django.db import models


class ApiKey(models.Model):
    user = models.ForeignKey(
        'users.User',
        on_delete=models.CASCADE,
        related_name='api_keys',
        db_column='user_id'
    )
    name = models.CharField(max_length=100)
    key_hash = models.CharField(max_length=64, unique=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    last_used_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "api_keys"
        unique_together = [['user', 'name']]

    def __str__(self):
        return f"{self.user.username} - {self.name}"

    @staticmethod
    def generate_key():
        """Génère une clé API unique avec préfixe lsk_"""
        return f"lsk_{secrets.token_urlsafe(32)}"

    @staticmethod
    def hash_key(key):
        """Hash la clé API pour le stockage sécurisé"""
        return hashlib.sha256(key.encode()).hexdigest()

    def verify_key(self, key):
        """Vérifie si une clé correspond à ce hash"""
        return self.key_hash == self.hash_key(key)