from django.core.management.base import BaseCommand
from django.contrib.auth.hashers import make_password
from users.models import Role, User


class Command(BaseCommand):
    """Initialise les rôles et crée les utilisateurs de test"""

    def handle(self, *args, **kwargs):
        admin_role, created = Role.objects.get_or_create(
            name="ADMIN",
            defaults={
                "can_post_login": True,
                "can_get_my_user": True,
                "can_get_users": True,
            },
        )
        if created:
            self.stdout.write(self.style.SUCCESS("✅ Rôle ADMIN créé"))
        else:
            self.stdout.write(self.style.WARNING("⚠️  Rôle ADMIN existe déjà"))

        user_role, created = Role.objects.get_or_create(
            name="USER",
            defaults={
                "can_post_login": True,
                "can_get_my_user": True,
                "can_get_users": False,
            },
        )
        if created:
            self.stdout.write(self.style.SUCCESS("✅ Rôle USER créé"))
        else:
            self.stdout.write(self.style.WARNING("⚠️  Rôle USER existe déjà"))

        ban_role, created = Role.objects.get_or_create(
            name="BAN",
            defaults={
                "can_post_login": False,
                "can_get_my_user": False,
                "can_get_users": False,
            },
        )
        if created:
            self.stdout.write(self.style.SUCCESS("✅ Rôle BAN créé"))
        else:
            self.stdout.write(self.style.WARNING("⚠️  Rôle BAN existe déjà"))

        if not User.objects.filter(email="admin@example.com").exists():
            User.objects.create(
                username="Admin",
                email="admin@example.com",
                password=make_password("admin123"),
                role=admin_role,
            )
            self.stdout.write(
                self.style.SUCCESS(
                    "✅ Utilisateur ADMIN créé (admin@example.com / admin123)"
                )
            )
        else:
            self.stdout.write(self.style.WARNING("⚠️  Utilisateur ADMIN existe déjà"))

        if not User.objects.filter(email="banned@example.com").exists():
            User.objects.create(
                username="Banned",
                email="banned@example.com",
                password=make_password("banned123"),
                role=ban_role,
            )
            self.stdout.write(
                self.style.SUCCESS(
                    "✅ Utilisateur BAN créé (banned@example.com / banned123)"
                )
            )
        else:
            self.stdout.write(self.style.WARNING("⚠️  Utilisateur BAN existe déjà"))

        users_without_role = User.objects.filter(role__isnull=True)
        count = users_without_role.update(role=user_role)
        if count > 0:
            self.stdout.write(
                self.style.SUCCESS(
                    f"✅ {count} utilisateur(s) mis à jour avec le rôle USER par défaut"
                )
            )

        self.stdout.write(self.style.SUCCESS("\n🎉 Initialisation terminée !"))
