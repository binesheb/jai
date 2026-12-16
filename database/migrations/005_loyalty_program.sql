CREATE TABLE IF NOT EXISTS loyalty_program_settings (
    organization_id UUID PRIMARY KEY REFERENCES organizations(id) ON DELETE CASCADE,
    program_name TEXT NOT NULL DEFAULT 'Rewards',
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    points_per_100_currency NUMERIC(10,4) NOT NULL DEFAULT 1 CHECK (points_per_100_currency >= 0),
    minimum_redemption_points BIGINT NOT NULL DEFAULT 100 CHECK (minimum_redemption_points >= 0),
    points_per_currency_unit NUMERIC(10,4) NOT NULL DEFAULT 1 CHECK (points_per_currency_unit > 0),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Every new tenant starts with a conservative, configurable loyalty program.
CREATE OR REPLACE FUNCTION jai_create_default_loyalty_program()
RETURNS TRIGGER AS $$
BEGIN
    INSERT INTO loyalty_program_settings (organization_id)
    VALUES (NEW.id)
    ON CONFLICT (organization_id) DO NOTHING;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_jai_default_loyalty_program ON organizations;
CREATE TRIGGER trg_jai_default_loyalty_program
AFTER INSERT ON organizations
FOR EACH ROW EXECUTE FUNCTION jai_create_default_loyalty_program();
