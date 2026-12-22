"""Fecha a API pública do Supabase para as tabelas do Django.

O Supabase publica o schema ``public`` em uma API acessível com uma chave que não é secreta. O
Django conecta como dono das tabelas e não é afetado. Fora do Supabase, os papéis não existem.
"""
from django.db import connections

API_ROLES = ("anon", "authenticated", "service_role")


def close_public_api(sender, using, **kwargs):
    connection = connections[using]
    if connection.vendor != "postgresql":
        return
    with connection.cursor() as cursor:
        cursor.execute("SELECT rolname FROM pg_roles WHERE rolname = ANY(%s)", [list(API_ROLES)])
        roles = ", ".join(row[0] for row in cursor.fetchall())
        if not roles:
            return
        cursor.execute(
            "SELECT c.relname FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace "
            "WHERE n.nspname = 'public' AND c.relkind IN ('r', 'p') AND NOT c.relrowsecurity "
            "AND pg_get_userbyid(c.relowner) = current_user"
        )
        for (table,) in cursor.fetchall():
            cursor.execute(f"ALTER TABLE public.{connection.ops.quote_name(table)} ENABLE ROW LEVEL SECURITY")
        for kind in ("TABLES", "SEQUENCES"):
            cursor.execute(f"REVOKE ALL ON ALL {kind} IN SCHEMA public FROM {roles}")
            cursor.execute(f"ALTER DEFAULT PRIVILEGES IN SCHEMA public REVOKE ALL ON {kind} FROM {roles}")
