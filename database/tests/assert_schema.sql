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
RETURNING id AS rls_org_one \gset

INSERT INTO organizations (name, slug)
VALUES ('RLS Test Two', 'rls-test-two')
RETURNING id AS rls_org_two \gset

INSERT INTO customers (organization_id, customer_code, full_name)
VALUES
    (:'rls_org_one', 'RLS-ONE', 'RLS Tenant One'),
    (:'rls_org_two', 'RLS-TWO', 'RLS Tenant Two');

SET LOCAL ROLE jai_app;
SELECT set_config('jai.organization_id', '', true);

DO $$
DECLARE visible_count INTEGER;
BEGIN
    SELECT count(*) INTO visible_count FROM customers;
    IF visible_count <> 0 THEN
        RAISE EXCEPTION 'tenant rows are visible without tenant context';
    END IF;
END;
$$;

SELECT set_config('jai.organization_id', :'rls_org_one', true);

DO $$
DECLARE visible_count INTEGER;
BEGIN
    SELECT count(*) INTO visible_count FROM customers;
    IF visible_count <> 1 THEN
        RAISE EXCEPTION 'application role can see rows outside its selected tenant';
    END IF;
    BEGIN
        INSERT INTO customers (organization_id, customer_code, full_name)
        VALUES (:'rls_org_two', 'RLS-CROSS-WRITE', 'Must Be Rejected');
        RAISE EXCEPTION 'cross-tenant insert unexpectedly succeeded';
    EXCEPTION WHEN insufficient_privilege THEN
        NULL;
    END;
END;
$$;

ROLLBACK;
