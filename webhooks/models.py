from django.db import models
import json


class WebhookLog(models.Model):
    """
    Log des webhooks reçus de Shopify
    Utile pour le debug et l'audit
    """

    STATUS_CHOICES = [
        ("success", "Success"),
        ("failed", "Failed"),
        ("invalid_signature", "Invalid Signature"),
    ]

    webhook_type = models.CharField(
        max_length=100
    )  # orders/create, products/update, etc.
    shopify_topic = models.CharField(max_length=100, blank=True, null=True)
    payload = models.JSONField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES)
    error_message = models.TextField(blank=True, null=True)
    signature_valid = models.BooleanField(default=False)
    processed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "webhook_logs"
        ordering = ["-processed_at"]

    def __str__(self):
        return f"{self.webhook_type} - {self.status} - {self.processed_at}"

    def get_payload_pretty(self):
        """Retourne le payload formaté pour affichage"""
        return json.dumps(self.payload, indent=2)
