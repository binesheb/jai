-- The organization insert trigger must provision its default loyalty settings
-- before the API can set transaction-local tenant context. Run this narrowly
-- scoped function as its owner; pin search_path to prevent object shadowing.

CREATE OR REPLACE FUNCTION jai_create_default_loyalty_program()
RETURNS TRIGGER
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public, pg_temp
AS $$
BEGIN
    INSERT INTO loyalty_program_settings (organization_id)
    VALUES (NEW.id)
    ON CONFLICT (organization_id) DO NOTHING;
    RETURN NEW;
END;
$$;
