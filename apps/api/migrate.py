from __future__ import annotations

import hashlib
import os
from pathlib import Path

import psycopg
from psycopg import sql

DB_HOST = os.getenv("JAI_DB_HOST", "postgres")
DB_PORT = int(os.getenv("JAI_DB_PORT", "5432"))
DB_NAME = os.getenv("JAI_POSTGRES_DB", "jai")
ADMIN_USER = os.getenv("JAI_POSTGRES_USER", "")
ADMIN_PASSWORD = os.getenv("JAI_POSTGRES_PASSWORD", "")
APP_USER = os.getenv("JAI_APP_DB_USER", "jai_app")
APP_PASSWORD = os.getenv("JAI_APP_DB_PASSWORD", "")
AI_USER = os.getenv("JAI_AI_DB_USER", "jai_ai")
AI_PASSWORD = os.getenv("JAI_AI_DB_PASSWORD", "")
MIGRATIONS_DIR = Path(os.getenv("JAI_MIGRATIONS_DIR", "/migrations"))


def main() -> None:
    if not ADMIN_USER or not ADMIN_PASSWORD:
        raise RuntimeError("PostgreSQL migration administrator credentials are required")
    if not APP_USER or not APP_PASSWORD or APP_USER == ADMIN_USER:
        raise RuntimeError("A separate application database role and password are required")
    if len(APP_PASSWORD) < 32:
        raise RuntimeError("Application database password must contain at least 32 characters")
    if not AI_USER or not AI_PASSWORD or AI_USER in {ADMIN_USER, APP_USER}:
        raise RuntimeError("A separate AI read-only database role and password are required")
    if len(AI_PASSWORD) < 32:
        raise RuntimeError("AI database password must contain at least 32 characters")

    files = sorted(MIGRATIONS_DIR.glob("[0-9]*.sql"))
    if not files:
        raise RuntimeError(f"No SQL migrations found in {MIGRATIONS_DIR}")

    with psycopg.connect(
        host=DB_HOST,
        port=DB_PORT,
        dbname=DB_NAME,
        user=ADMIN_USER,
        password=ADMIN_PASSWORD,
        connect_timeout=10,
        autocommit=True,
    ) as conn:
        conn.execute("SELECT pg_advisory_lock(741258963, 1)")
        try:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS public.jai_schema_migrations (
                    version TEXT PRIMARY KEY,
                    filename TEXT NOT NULL,
                    checksum TEXT NOT NULL,
                    applied_at TIMESTAMPTZ NOT NULL DEFAULT now()
                )
                """
            )

            role_exists = conn.execute(
                "SELECT 1 FROM pg_roles WHERE rolname = %s",
                (APP_USER,),
            ).fetchone()
            if role_exists:
                conn.execute(
                    sql.SQL("ALTER ROLE {} WITH LOGIN PASSWORD {} NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS NOINHERIT").format(
                        sql.Identifier(APP_USER), sql.Literal(APP_PASSWORD)
                    )
                )
            else:
                conn.execute(
                    sql.SQL("CREATE ROLE {} LOGIN PASSWORD {} NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS NOINHERIT").format(
                        sql.Identifier(APP_USER), sql.Literal(APP_PASSWORD)
                    )
                )

            ai_role_exists = conn.execute(
                "SELECT 1 FROM pg_roles WHERE rolname = %s",
                (AI_USER,),
            ).fetchone()
            if ai_role_exists:
                conn.execute(
                    sql.SQL("ALTER ROLE {} WITH LOGIN PASSWORD {} NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS NOINHERIT").format(
                        sql.Identifier(AI_USER), sql.Literal(AI_PASSWORD)
                    )
                )
            else:
                conn.execute(
                    sql.SQL("CREATE ROLE {} LOGIN PASSWORD {} NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS NOINHERIT").format(
                        sql.Identifier(AI_USER), sql.Literal(AI_PASSWORD)
                    )
                )

            for path in files:
                version = path.name.split("_", 1)[0]
                content = path.read_text(encoding="utf-8")
                checksum = hashlib.sha256(content.encode("utf-8")).hexdigest()
                applied = conn.execute(
                    "SELECT checksum FROM public.jai_schema_migrations WHERE version = %s",
                    (version,),
                ).fetchone()
                if applied:
                    if applied[0] != checksum:
                        raise RuntimeError(
                            f"Applied migration {version} checksum changed. "
                            "Create a new migration instead of editing an applied migration."
                        )
                    print(f"[SKIP] {path.name}")
                    continue

                print(f"[APPLY] {path.name}")
                with conn.transaction():
                    conn.execute(content, prepare=False)
                    conn.execute(
                        """
                        INSERT INTO public.jai_schema_migrations (version, filename, checksum)
                        VALUES (%s, %s, %s)
                        """,
                        (version, path.name, checksum),
                    )
                print(f"[OK] {path.name}")

            app_role = sql.Identifier(APP_USER)
            ai_role = sql.Identifier(AI_USER)
            admin_role = sql.Identifier(ADMIN_USER)
            db_identifier = sql.Identifier(DB_NAME)
            conn.execute(
                sql.SQL("REVOKE {} FROM {}").format(admin_role, app_role)
            )
            conn.execute(
                sql.SQL("GRANT CONNECT ON DATABASE {} TO {}").format(db_identifier, app_role)
            )
            conn.execute(
                sql.SQL("GRANT USAGE ON SCHEMA public TO {}").format(app_role)
            )
            conn.execute(
                sql.SQL(
                    "GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO {}"
                ).format(app_role)
            )
            conn.execute(
                sql.SQL("REVOKE ALL ON TABLE public.jai_schema_migrations FROM {}").format(app_role)
            )
            conn.execute(
                sql.SQL(
                    "GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO {}"
                ).format(app_role)
            )
            conn.execute(
                sql.SQL(
                    "ALTER DEFAULT PRIVILEGES FOR ROLE {} IN SCHEMA public "
                    "GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO {}"
                ).format(admin_role, app_role)
            )
            conn.execute(
                sql.SQL(
                    "ALTER DEFAULT PRIVILEGES FOR ROLE {} IN SCHEMA public "
                    "GRANT USAGE, SELECT ON SEQUENCES TO {}"
                ).format(admin_role, app_role)
            )

            # AI queries run through a distinct non-owner role. It can read
            # tenant-protected tables and append audit events, but cannot mutate
            # business records, access migration history, or inherit app/admin.
            conn.execute(sql.SQL("REVOKE {} FROM {}").format(admin_role, ai_role))
            conn.execute(sql.SQL("REVOKE {} FROM {}").format(app_role, ai_role))
            conn.execute(sql.SQL("GRANT CONNECT ON DATABASE {} TO {}").format(db_identifier, ai_role))
            conn.execute(sql.SQL("GRANT USAGE ON SCHEMA public TO {}").format(ai_role))
            conn.execute(sql.SQL("REVOKE ALL ON ALL TABLES IN SCHEMA public FROM {}").format(ai_role))
            conn.execute(
                sql.SQL("GRANT SELECT (id, code, name) ON TABLE public.locations TO {}").format(ai_role)
            )
            conn.execute(
                sql.SQL("GRANT SELECT (id, customer_code, full_name) ON TABLE public.customers TO {}").format(ai_role)
            )
            conn.execute(
                sql.SQL("GRANT SELECT (id, sku, name) ON TABLE public.products TO {}").format(ai_role)
            )
            conn.execute(
                sql.SQL("GRANT SELECT (id, location_id, sale_at, net_amount, currency) ON TABLE public.sales TO {}").format(ai_role)
            )
            conn.execute(
                sql.SQL("GRANT SELECT (sale_id, product_id, quantity, line_total) ON TABLE public.sale_items TO {}").format(ai_role)
            )
            conn.execute(
                sql.SQL("GRANT SELECT (customer_id, tier, points_balance) ON TABLE public.loyalty_accounts TO {}").format(ai_role)
            )
            conn.execute(
                sql.SQL("GRANT SELECT (id, title) ON TABLE public.knowledge_documents TO {}").format(ai_role)
            )
            conn.execute(
                sql.SQL("GRANT SELECT (document_id, chunk_index, content, embedding) ON TABLE public.knowledge_chunks TO {}").format(ai_role)
            )
            conn.execute(
                sql.SQL(
                    "GRANT INSERT (organization_id, actor_user_id, action, resource_type, "
                    "resource_id, outcome, metadata) ON TABLE public.audit_events TO {}"
                ).format(ai_role)
            )
            conn.execute(sql.SQL("REVOKE ALL ON ALL SEQUENCES IN SCHEMA public FROM {}").format(ai_role))
            conn.execute(
                sql.SQL("GRANT USAGE ON SEQUENCE public.audit_events_id_seq TO {}").format(ai_role)
            )
            print(f"[OK] Application role {APP_USER} has least-privilege DML access.")
            print(f"[OK] AI role {AI_USER} has tenant-scoped read access and audit-only inserts.")
        finally:
            conn.execute("SELECT pg_advisory_unlock(741258963, 1)")


if __name__ == "__main__":
    main()
