-- Defense-in-depth tenant row isolation for the application database role.
-- Each tenant-scoped API transaction sets jai.organization_id with SET LOCAL.
-- Missing tenant context intentionally returns no tenant rows and rejects writes.

ALTER TABLE locations ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS jai_tenant_isolation ON locations;
CREATE POLICY jai_tenant_isolation ON locations
    USING (organization_id = NULLIF(current_setting('jai.organization_id', true), '')::uuid)
    WITH CHECK (organization_id = NULLIF(current_setting('jai.organization_id', true), '')::uuid);

ALTER TABLE customers ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS jai_tenant_isolation ON customers;
CREATE POLICY jai_tenant_isolation ON customers
    USING (organization_id = NULLIF(current_setting('jai.organization_id', true), '')::uuid)
    WITH CHECK (organization_id = NULLIF(current_setting('jai.organization_id', true), '')::uuid);

ALTER TABLE products ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS jai_tenant_isolation ON products;
CREATE POLICY jai_tenant_isolation ON products
    USING (organization_id = NULLIF(current_setting('jai.organization_id', true), '')::uuid)
    WITH CHECK (organization_id = NULLIF(current_setting('jai.organization_id', true), '')::uuid);

ALTER TABLE sales ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS jai_tenant_isolation ON sales;
CREATE POLICY jai_tenant_isolation ON sales
    USING (organization_id = NULLIF(current_setting('jai.organization_id', true), '')::uuid)
    WITH CHECK (organization_id = NULLIF(current_setting('jai.organization_id', true), '')::uuid);

ALTER TABLE sale_items ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS jai_tenant_isolation ON sale_items;
CREATE POLICY jai_tenant_isolation ON sale_items
    USING (organization_id = NULLIF(current_setting('jai.organization_id', true), '')::uuid)
    WITH CHECK (organization_id = NULLIF(current_setting('jai.organization_id', true), '')::uuid);

ALTER TABLE loyalty_accounts ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS jai_tenant_isolation ON loyalty_accounts;
CREATE POLICY jai_tenant_isolation ON loyalty_accounts
    USING (organization_id = NULLIF(current_setting('jai.organization_id', true), '')::uuid)
    WITH CHECK (organization_id = NULLIF(current_setting('jai.organization_id', true), '')::uuid);

ALTER TABLE loyalty_transactions ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS jai_tenant_isolation ON loyalty_transactions;
CREATE POLICY jai_tenant_isolation ON loyalty_transactions
    USING (organization_id = NULLIF(current_setting('jai.organization_id', true), '')::uuid)
    WITH CHECK (organization_id = NULLIF(current_setting('jai.organization_id', true), '')::uuid);

ALTER TABLE loyalty_program_settings ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS jai_tenant_isolation ON loyalty_program_settings;
CREATE POLICY jai_tenant_isolation ON loyalty_program_settings
    USING (organization_id = NULLIF(current_setting('jai.organization_id', true), '')::uuid)
    WITH CHECK (organization_id = NULLIF(current_setting('jai.organization_id', true), '')::uuid);

ALTER TABLE audit_events ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS jai_tenant_isolation ON audit_events;
CREATE POLICY jai_tenant_isolation ON audit_events
    USING (organization_id = NULLIF(current_setting('jai.organization_id', true), '')::uuid)
    WITH CHECK (organization_id = NULLIF(current_setting('jai.organization_id', true), '')::uuid);

ALTER TABLE knowledge_documents ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS jai_tenant_isolation ON knowledge_documents;
CREATE POLICY jai_tenant_isolation ON knowledge_documents
    USING (
        organization_id IS NULL
        OR organization_id = NULLIF(current_setting('jai.organization_id', true), '')::uuid
    )
    WITH CHECK (
        organization_id IS NULL
        OR organization_id = NULLIF(current_setting('jai.organization_id', true), '')::uuid
    );

ALTER TABLE knowledge_chunks ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS jai_tenant_isolation ON knowledge_chunks;
CREATE POLICY jai_tenant_isolation ON knowledge_chunks
    USING (
        organization_id IS NULL
        OR organization_id = NULLIF(current_setting('jai.organization_id', true), '')::uuid
    )
    WITH CHECK (
        organization_id IS NULL
        OR organization_id = NULLIF(current_setting('jai.organization_id', true), '')::uuid
    );
