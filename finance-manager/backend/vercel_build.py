"""Build na Vercel. Só a versão de produção altera o banco; prévias não aplicam migrations."""
import os

os.environ["DJANGO_SETTINGS_MODULE"] = "config.settings.vercel"

if __name__ == "__main__":
    if os.environ.get("VERCEL_ENV") != "production":
        print("Não é produção: migrations ignoradas.")
    else:
        import django
        from django.core.management import call_command

        django.setup()
        call_command("createcachetable")
        call_command("migrate", interactive=False)
