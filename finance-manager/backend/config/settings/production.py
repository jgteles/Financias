from django.core.exceptions import ImproperlyConfigured

from .base import *

DEBUG = False
if SECRET_KEY == INSECURE_SECRET_KEY or len(SECRET_KEY) < 32:
    raise ImproperlyConfigured("Defina SECRET_KEY com pelo menos 32 caracteres aleatórios.")

SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SECURE_SSL_REDIRECT = env.bool("SECURE_SSL_REDIRECT", default=True)
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True

# Cadastro fechado: só os e-mails listados criam conta.
SIGNUP_ALLOWED_EMAILS = [email.lower() for email in env.list("SIGNUP_ALLOWED_EMAILS", default=[])]
PLUGGY_WEBHOOK_REQUIRE_SIGNATURE = True

# As tentativas ficam no banco porque cada instância tem a própria memória.
CACHES = {"default": {"BACKEND": "django.core.cache.backends.db.DatabaseCache", "LOCATION": "django_cache"}}
REST_FRAMEWORK = {
    **REST_FRAMEWORK,
    "NUM_PROXIES": 1,
    "DEFAULT_THROTTLE_RATES": {"auth_ip": "20/hour", "auth_email": "10/hour"},
}
SPECTACULAR_SETTINGS = {**SPECTACULAR_SETTINGS, "SERVE_PERMISSIONS": ["rest_framework.permissions.IsAdminUser"]}
