import os
from datetime import timedelta
from pathlib import Path

import dj_database_url
import environ
from celery.schedules import crontab

BASE_DIR = Path(__file__).resolve().parent.parent.parent
env = environ.Env(DEBUG=(bool, False))
environ.Env.read_env(BASE_DIR / ".env")

INSECURE_SECRET_KEY = "unsafe-development-key-change-me"
SECRET_KEY = env("SECRET_KEY", default=INSECURE_SECRET_KEY)
DEBUG = env.bool("DEBUG", default=True)
ALLOWED_HOSTS = env.list("ALLOWED_HOSTS", default=["localhost", "127.0.0.1", "backend"])

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "rest_framework",
    "rest_framework_simplejwt",
    "rest_framework_simplejwt.token_blacklist",
    "drf_spectacular",
    "corsheaders",
    "django_filters",
    "apps.users.apps.UsersConfig",
    "apps.banking.apps.BankingConfig",
    "apps.accounts.apps.AccountsConfig",
    "apps.transactions.apps.TransactionsConfig",
    "apps.investments.apps.InvestmentsConfig",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

TEMPLATES = [{
    "BACKEND": "django.template.backends.django.DjangoTemplates",
    "DIRS": [],
    "APP_DIRS": True,
    "OPTIONS": {"context_processors": [
        "django.template.context_processors.request",
        "django.contrib.auth.context_processors.auth",
        "django.contrib.messages.context_processors.messages",
    ]},
}]

DATABASES = {
    "default": dj_database_url.parse(
        env("DATABASE_URL", default=f"sqlite:///{BASE_DIR / 'db.sqlite3'}"),
        conn_max_age=600,
    )
}

AUTH_USER_MODEL = "users.User"
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"}, {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
]

LANGUAGE_CODE = "pt-br"
TIME_ZONE = "America/Sao_Paulo"
USE_I18N = True
USE_TZ = True

STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

CORS_ALLOWED_ORIGINS = env.list("CORS_ALLOWED_ORIGINS", default=["http://localhost:5173"])
CORS_ALLOW_CREDENTIALS = True

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": ("rest_framework_simplejwt.authentication.JWTAuthentication",),
    "DEFAULT_PERMISSION_CLASSES": ("rest_framework.permissions.IsAuthenticated",),
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    "DEFAULT_PAGINATION_CLASS": "rest_framework.pagination.PageNumberPagination",
    "PAGE_SIZE": 20,
    "EXCEPTION_HANDLER": "config.exceptions.standard_exception_handler",
}

SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=env.int("JWT_ACCESS_TOKEN_LIFETIME", default=30)),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=env.int("JWT_REFRESH_TOKEN_LIFETIME", default=7)),
    "ROTATE_REFRESH_TOKENS": True,
    "BLACKLIST_AFTER_ROTATION": True,
    "AUTH_HEADER_TYPES": ("Bearer",),
}

SPECTACULAR_SETTINGS = {
    "TITLE": "Finance Manager API",
    "DESCRIPTION": "API da plataforma Finance Manager",
    "VERSION": "1.0.0",
    "SERVE_INCLUDE_SCHEMA": False,
}

# "celery" no Docker; "vercel" usa a Vercel Queues (config/jobs.py).
JOB_BACKEND = "celery"
CRON_SECRET = ""
# None deixa o cadastro aberto; uma lista aceita só esses e-mails.
SIGNUP_ALLOWED_EMAILS = None

CELERY_BROKER_URL = env("REDIS_URL", default="redis://localhost:6379/0")
CELERY_RESULT_BACKEND = env("REDIS_URL", default="redis://localhost:6379/0")
CELERY_TASK_ALWAYS_EAGER = False
# Dia de referência dos snapshots e fuso do agendador. TIME_ZONE (exibição) não muda.
INVESTMENTS_TIME_ZONE = env("INVESTMENTS_TIME_ZONE", default="America/Manaus")
# Dias corridos até um saldo ser considerado defasado (cobre fim de semana com feriado).
INVESTMENTS_STALE_AFTER_DAYS = env.int("INVESTMENTS_STALE_AFTER_DAYS", default=4)

CELERY_TIMEZONE = INVESTMENTS_TIME_ZONE
CELERY_BEAT_SCHEDULE = {
    "sync-investments-daily": {
        "task": "apps.investments.tasks.sync_all_investments",
        "schedule": crontab(hour=22, minute=15),
    },
    "capture-portfolio-snapshots-daily": {
        "task": "apps.investments.tasks.capture_daily_snapshots",
        "schedule": crontab(hour=23, minute=30),
    },
}

PLUGGY_API_URL = env("PLUGGY_API_URL", default="https://api.pluggy.ai")
PLUGGY_CLIENT_ID = env("PLUGGY_CLIENT_ID", default="")
PLUGGY_CLIENT_KEY = env("PLUGGY_CLIENT_KEY", default="")
PLUGGY_WEBHOOK_SECRET = env("PLUGGY_WEBHOOK_SECRET", default="")
PLUGGY_WEBHOOK_REQUIRE_SIGNATURE = False
PLUGGY_ENVIRONMENT = env("PLUGGY_ENVIRONMENT", default="sandbox")
