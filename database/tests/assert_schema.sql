DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM information_schema.columns
        WHERE table_schema = 'public'
          AND table_name = 'sale_items'
          AND column_name = 'organization_id'
          AND is_nullable = 'NO'
    ) THEN
        RAISE EXCEPTION 'sale_items.organization_id is missing or nullable';
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM information_schema.tables
        WHERE table_schema = 'public'
          AND table_name = 'loyalty_program_settings'
    ) THEN
        RAISE EXCEPTION 'loyalty_program_settings table is missing';
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM pg_trigger
        WHERE tgname = 'trg_jai_default_loyalty_program'
          AND NOT tgisinternal
    ) THEN
        RAISE EXCEPTION 'default loyalty program trigger is missing';
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM pg_extension WHERE extname = 'vector'
    ) THEN
        RAISE EXCEPTION 'pgvector extension is not installed';
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM pg_indexes
        WHERE schemaname = 'public'
          AND indexname = 'idx_knowledge_chunks_embedding_hnsw'
    ) THEN
        RAISE EXCEPTION 'knowledge embedding HNSW index is missing';
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conname = 'fk_sales_location_tenant'
    ) THEN
        RAISE EXCEPTION 'tenant-safe sales/location foreign key is missing';
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM pg_roles
        WHERE rolname = 'jai_app' AND NOT rolsuper AND NOT rolcreatedb AND NOT rolcreaterole AND NOT rolbypassrls AND NOT rolinherit
    ) THEN
        RAISE EXCEPTION 'restricted jai_app database role is missing or over-privileged';
    END IF;

    IF NOT has_table_privilege('jai_app', 'public.customers', 'SELECT')
       OR NOT has_table_privilege('jai_app', 'public.customers', 'INSERT') THEN
        RAISE EXCEPTION 'application role lacks required customer DML privileges';
    END IF;

    IF has_table_privilege('jai_app', 'public.jai_schema_migrations', 'SELECT')
       OR has_table_privilege('jai_app', 'public.jai_schema_migrations', 'INSERT') THEN
        RAISE EXCEPTION 'application role can access migration tracking table';
    END IF;

    IF has_schema_privilege('jai_app', 'public', 'CREATE') THEN
        RAISE EXCEPTION 'application role can create database objects';
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM pg_roles
        WHERE rolname = 'jai_ai'
          AND rolcanlogin
          AND NOT rolsuper AND NOT rolcreatedb AND NOT rolcreaterole
          AND NOT rolbypassrls AND NOT rolinherit
    ) THEN
        RAISE EXCEPTION 'restricted jai_ai database role is missing or over-privileged';
    END IF;

    IF NOT has_column_privilege('jai_ai', 'public.sales', 'net_amount', 'SELECT')
       OR NOT has_column_privilege('jai_ai', 'public.customers', 'full_name', 'SELECT')
       OR NOT has_column_privilege('jai_ai', 'public.knowledge_chunks', 'embedding', 'SELECT')
       OR NOT has_column_privilege('jai_ai', 'public.audit_events', 'action', 'INSERT')
       OR NOT has_sequence_privilege('jai_ai', 'public.audit_events_id_seq', 'USAGE') THEN
        RAISE EXCEPTION 'AI role lacks required column-scoped read/audit privileges';
    END IF;

    IF has_table_privilege('jai_ai', 'public.sales', 'INSERT')
       OR has_table_privilege('jai_ai', 'public.sales', 'UPDATE')
       OR has_table_privilege('jai_ai', 'public.sales', 'DELETE')
       OR has_table_privilege('jai_ai', 'public.users', 'SELECT')
       OR has_table_privilege('jai_ai', 'public.organization_memberships', 'SELECT')
       OR has_table_privilege('jai_ai', 'public.audit_events', 'SELECT')
       OR has_sequence_privilege('jai_ai', 'public.audit_events_id_seq', 'SELECT')
       OR has_table_privilege('jai_ai', 'public.jai_schema_migrations', 'SELECT')
       OR has_column_privilege('jai_ai', 'public.customers', 'mobile', 'SELECT')
       OR has_column_privilege('jai_ai', 'public.customers', 'email', 'SELECT')
       OR has_column_privilege('jai_ai', 'public.customers', 'birthday', 'SELECT')
       OR has_column_privilege('jai_ai', 'public.audit_events', 'correlation_id', 'INSERT') THEN
        RAISE EXCEPTION 'AI role has excess business, identity, audit or migration privileges';
    END IF;

    IF pg_has_role('jai_ai', 'jai_app', 'MEMBER')
       OR pg_has_role('jai_ai', 'jai_admin', 'MEMBER') THEN
        RAISE EXCEPTION 'AI role inherits application or administrator privileges';
    END IF;
END;
$$;


DO $$
DECLARE
    tenant_table TEXT;
BEGIN
    FOREACH tenant_table IN ARRAY ARRAY[
        'locations', 'customers', 'products', 'sales', 'sale_items',
        'loyalty_accounts', 'loyalty_transactions', 'loyalty_program_settings',
        'audit_events', 'knowledge_documents', 'knowledge_chunks'
    ] LOOP
        IF NOT EXISTS (
            SELECT 1 FROM pg_class
            WHERE relname = tenant_table AND relrowsecurity = TRUE
        ) THEN
            RAISE EXCEPTION 'row-level security is not enabled on %', tenant_table;
        END IF;
    END LOOP;

END;
$$;


DO $$
DECLARE
    tenant_table TEXT;
BEGIN
    FOREACH tenant_table IN ARRAY ARRAY[
        'locations', 'customers', 'products', 'sales', 'sale_items',
        'loyalty_accounts', 'loyalty_transactions', 'loyalty_program_settings',
        'audit_events', 'knowledge_documents', 'knowledge_chunks'
    ] LOOP
        IF NOT EXISTS (
            SELECT 1 FROM pg_class
            WHERE relname = tenant_table AND relrowsecurity = TRUE
        ) THEN
            RAISE EXCEPTION 'row-level security is not enabled on %', tenant_table;
        END IF;
    END LOOP;
END;
$$;

-- Exercise the application role against two tenants. The test transaction is
-- rolled back, so it does not leave fixture data in the CI database.
BEGIN;

INSERT INTO organizations (name, slug)
VALUES ('RLS Test One', 'rls-test-one')
ON CONFLICT (slug) DO NOTHING;

INSERT INTO organizations (name, slug)
VALUES ('RLS Test Two', 'rls-test-two')
ON CONFLICT (slug) DO NOTHING;

INSERT INTO customers (organization_id, customer_code, full_name)
SELECT id, 'RLS-ONE', 'RLS Tenant One'
FROM organizations WHERE slug = 'rls-test-one'
ON CONFLICT (organization_id, customer_code) DO NOTHING;

INSERT INTO customers (organization_id, customer_code, full_name)
SELECT id, 'RLS-TWO', 'RLS Tenant Two'
FROM organizations WHERE slug = 'rls-test-two'
ON CONFLICT (organization_id, customer_code) DO NOTHING;

SET LOCAL ROLE jai_app;

DO $$
DECLARE
    org_one UUID;
    org_two UUID;
    visible_count INTEGER;
BEGIN
    SELECT id INTO org_one FROM organizations WHERE slug = 'rls-test-one';
    SELECT id INTO org_two FROM organizations WHERE slug = 'rls-test-two';

    PERFORM set_config('jai.organization_id', '', true);
    SELECT count(*) INTO visible_count FROM customers;
    IF visible_count <> 0 THEN
        RAISE EXCEPTION 'tenant rows are visible without tenant context';
    END IF;

    PERFORM set_config('jai.organization_id', org_one::text, true);
    SELECT count(*) INTO visible_count FROM customers;
    IF visible_count <> 1 THEN
        RAISE EXCEPTION 'application role can see rows outside its selected tenant';
    END IF;

    BEGIN
        INSERT INTO customers (organization_id, customer_code, full_name)
        VALUES (org_two, 'RLS-CROSS-WRITE', 'Must Be Rejected');
        RAISE EXCEPTION 'cross-tenant insert unexpectedly succeeded';
    EXCEPTION WHEN insufficient_privilege THEN
        NULL;
    END;
END;
$$;

ROLLBACK;
