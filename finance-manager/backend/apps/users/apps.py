from django.apps import AppConfig


class UsersConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.users"

    def ready(self):
        from django.db.models.signals import post_migrate

        from config.db_security import close_public_api

        post_migrate.connect(close_public_api, sender=self)
