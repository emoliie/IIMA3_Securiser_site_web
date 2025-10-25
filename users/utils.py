from django.core.cache import cache
from rest_framework.exceptions import Throttled
from datetime import datetime, timedelta


class LoginRateLimiter:
    """
    Rate limiter pour les tentatives de connexion
    """

    @staticmethod
    def check_rate_limit(email):
        """
        Vérifie si l'utilisateur peut tenter de se connecter
        Retourne True si autorisé, raise Throttled sinon
        """
        cache_key = f"login_attempt_{email}"
        last_attempt = cache.get(cache_key)

        if last_attempt:
            # Calculer le temps écoulé depuis la dernière tentative
            time_passed = (datetime.now() - last_attempt).total_seconds()

            if time_passed < 5:  # Moins de 5 secondes
                wait_time = 5 - time_passed
                raise Throttled(
                    detail=f"Trop de tentatives. Réessayez dans {wait_time:.1f} secondes",
                    wait=wait_time,
                )

        # Enregistrer cette tentative
        cache.set(cache_key, datetime.now(), timeout=5)  # Expire après 5 secondes
        return True
