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
