-- Enforce tenant-consistent references at the database boundary.
-- Idempotent so an existing initdb-based deployment can be adopted by the
-- tracked migration runner without dropping or rewriting customer data.

ALTER TABLE sale_items
    ADD COLUMN IF NOT EXISTS organization_id UUID;

UPDATE sale_items si
SET organization_id = s.organization_id
FROM sales s
WHERE s.id = si.sale_id
  AND si.organization_id IS NULL;

ALTER TABLE sale_items
    ALTER COLUMN organization_id SET NOT NULL;

DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'uq_locations_organization_id') THEN
        ALTER TABLE locations ADD CONSTRAINT uq_locations_organization_id UNIQUE (organization_id, id);
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'uq_customers_organization_id') THEN
        ALTER TABLE customers ADD CONSTRAINT uq_customers_organization_id UNIQUE (organization_id, id);
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'fk_customers_preferred_location_tenant') THEN
        ALTER TABLE customers ADD CONSTRAINT fk_customers_preferred_location_tenant
            FOREIGN KEY (organization_id, preferred_location_id)
            REFERENCES locations (organization_id, id);
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'uq_products_organization_id') THEN
        ALTER TABLE products ADD CONSTRAINT uq_products_organization_id UNIQUE (organization_id, id);
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'uq_sales_organization_id') THEN
        ALTER TABLE sales ADD CONSTRAINT uq_sales_organization_id UNIQUE (organization_id, id);
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'fk_sales_location_tenant') THEN
        ALTER TABLE sales ADD CONSTRAINT fk_sales_location_tenant
            FOREIGN KEY (organization_id, location_id)
            REFERENCES locations (organization_id, id);
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'fk_sales_customer_tenant') THEN
        ALTER TABLE sales ADD CONSTRAINT fk_sales_customer_tenant
            FOREIGN KEY (organization_id, customer_id)
            REFERENCES customers (organization_id, id);
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'uq_loyalty_accounts_organization_id') THEN
        ALTER TABLE loyalty_accounts ADD CONSTRAINT uq_loyalty_accounts_organization_id UNIQUE (organization_id, id);
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'fk_loyalty_accounts_customer_tenant') THEN
        ALTER TABLE loyalty_accounts ADD CONSTRAINT fk_loyalty_accounts_customer_tenant
            FOREIGN KEY (organization_id, customer_id)
            REFERENCES customers (organization_id, id);
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'fk_loyalty_transactions_account_tenant') THEN
        ALTER TABLE loyalty_transactions ADD CONSTRAINT fk_loyalty_transactions_account_tenant
            FOREIGN KEY (organization_id, loyalty_account_id)
            REFERENCES loyalty_accounts (organization_id, id);
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'fk_sale_items_sale_tenant') THEN
        ALTER TABLE sale_items ADD CONSTRAINT fk_sale_items_sale_tenant
            FOREIGN KEY (organization_id, sale_id)
            REFERENCES sales (organization_id, id);
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'fk_sale_items_product_tenant') THEN
        ALTER TABLE sale_items ADD CONSTRAINT fk_sale_items_product_tenant
            FOREIGN KEY (organization_id, product_id)
            REFERENCES products (organization_id, id);
    END IF;
END;
$$;

CREATE INDEX IF NOT EXISTS idx_sale_items_org_sale
    ON sale_items (organization_id, sale_id);
