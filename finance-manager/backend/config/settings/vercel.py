from .production import *

# Endereços que a própria Vercel informa; ALLOWED_HOSTS serve para um domínio próprio.
ALLOWED_HOSTS = [
    *env.list("ALLOWED_HOSTS", default=[]),
    *filter(None, (env(name, default="") for name in (
        "VERCEL_URL", "VERCEL_BRANCH_URL", "VERCEL_PROJECT_PRODUCTION_URL",
    ))),
]
CORS_ALLOWED_ORIGINS = []  # Site e API saem pelo mesmo endereço.

# Pooler do Supabase em modo transação (porta 6543): sem conexão persistente nem cursor no servidor.
DATABASES = {
    "default": {
        **dj_database_url.parse(
            env("DATABASE_URL"), conn_max_age=0, ssl_require=env.bool("DATABASE_SSL_REQUIRE", default=True),
        ),
        "DISABLE_SERVER_SIDE_CURSORS": True,
    }
}

JOB_BACKEND = "vercel"
CRON_SECRET = env("CRON_SECRET", default="")
MIDDLEWARE = ["config.middleware.VercelHeadersMiddleware", *MIDDLEWARE]
