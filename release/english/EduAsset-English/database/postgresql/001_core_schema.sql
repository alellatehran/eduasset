-- EduAsset enterprise PostgreSQL schema, v1
-- Multi-organization / multi-campus foundation. No user/account tables yet by design.
BEGIN;
CREATE TABLE IF NOT EXISTS organizations (
 id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 code VARCHAR(40) NOT NULL UNIQUE, name VARCHAR(240) NOT NULL,
 legal_name VARCHAR(300), country_code CHAR(2), timezone VARCHAR(80) NOT NULL DEFAULT 'UTC',
 default_currency CHAR(3) NOT NULL DEFAULT 'USD', is_active BOOLEAN NOT NULL DEFAULT TRUE,
 created_at TIMESTAMPTZ NOT NULL DEFAULT now(), updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS campuses (
 id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 organization_id BIGINT NOT NULL REFERENCES organizations(id), code VARCHAR(40) NOT NULL,
 name VARCHAR(240) NOT NULL, address TEXT, city VARCHAR(120), region VARCHAR(120), country_code CHAR(2),
 is_active BOOLEAN NOT NULL DEFAULT TRUE, created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
 UNIQUE(organization_id,code)
);
CREATE TABLE IF NOT EXISTS buildings (
 id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 campus_id BIGINT NOT NULL REFERENCES campuses(id), code VARCHAR(40) NOT NULL,
 name VARCHAR(240) NOT NULL, building_type VARCHAR(60), address TEXT,
 UNIQUE(campus_id,code)
);
CREATE TABLE IF NOT EXISTS rooms (
 id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 building_id BIGINT NOT NULL REFERENCES buildings(id), code VARCHAR(40) NOT NULL,
 name VARCHAR(180) NOT NULL, floor_label VARCHAR(40), room_type VARCHAR(60),
 UNIQUE(building_id,code)
);
CREATE TABLE IF NOT EXISTS categories (
 id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 organization_id BIGINT NOT NULL REFERENCES organizations(id), parent_id BIGINT REFERENCES categories(id),
 code VARCHAR(60) NOT NULL, name_fa VARCHAR(180), name_en VARCHAR(180) NOT NULL,
 description TEXT, is_active BOOLEAN NOT NULL DEFAULT TRUE,
 UNIQUE(organization_id,code)
);
CREATE TABLE IF NOT EXISTS vendors (
 id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 organization_id BIGINT NOT NULL REFERENCES organizations(id), code VARCHAR(60) NOT NULL,
 name VARCHAR(240) NOT NULL, contact_name VARCHAR(180), email VARCHAR(254), phone VARCHAR(50),
 address TEXT, tax_identifier VARCHAR(100), is_active BOOLEAN NOT NULL DEFAULT TRUE,
 UNIQUE(organization_id,code)
);
CREATE TABLE IF NOT EXISTS assets (
 id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 organization_id BIGINT NOT NULL REFERENCES organizations(id), campus_id BIGINT NOT NULL REFERENCES campuses(id),
 category_id BIGINT REFERENCES categories(id), vendor_id BIGINT REFERENCES vendors(id),
 parent_asset_id BIGINT REFERENCES assets(id), room_id BIGINT REFERENCES rooms(id),
 asset_code VARCHAR(100) NOT NULL, barcode VARCHAR(160), serial_number VARCHAR(180),
 name VARCHAR(300) NOT NULL, description TEXT, asset_type VARCHAR(40) NOT NULL DEFAULT 'physical',
 brand VARCHAR(120), model VARCHAR(160), manufacturer VARCHAR(180),
 status VARCHAR(40) NOT NULL DEFAULT 'active', condition VARCHAR(40) NOT NULL DEFAULT 'good',
 purchase_date DATE, purchase_cost NUMERIC(18,2) NOT NULL DEFAULT 0, currency CHAR(3) NOT NULL DEFAULT 'USD',
 purchase_order_number VARCHAR(100), funding_source VARCHAR(180), warranty_start DATE, warranty_end DATE,
 useful_life_months INTEGER, depreciation_method VARCHAR(40), salvage_value NUMERIC(18,2),
 assigned_to_name VARCHAR(200), is_archived BOOLEAN NOT NULL DEFAULT FALSE,
 created_at TIMESTAMPTZ NOT NULL DEFAULT now(), updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
 UNIQUE(organization_id,asset_code), UNIQUE(organization_id,serial_number)
);
CREATE INDEX IF NOT EXISTS idx_assets_org_campus_status ON assets(organization_id,campus_id,status) WHERE is_archived=FALSE;
CREATE INDEX IF NOT EXISTS idx_assets_org_category ON assets(organization_id,category_id);
CREATE INDEX IF NOT EXISTS idx_assets_serial ON assets(serial_number) WHERE serial_number IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_assets_warranty ON assets(organization_id,warranty_end) WHERE is_archived=FALSE;
CREATE TABLE IF NOT EXISTS asset_assignments (
 id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY, asset_id BIGINT NOT NULL REFERENCES assets(id),
 assigned_to_name VARCHAR(200) NOT NULL, room_id BIGINT REFERENCES rooms(id),
 assigned_at TIMESTAMPTZ NOT NULL DEFAULT now(), returned_at TIMESTAMPTZ,
 notes TEXT, CHECK(returned_at IS NULL OR returned_at>=assigned_at)
);
CREATE INDEX IF NOT EXISTS idx_assignments_asset_active ON asset_assignments(asset_id) WHERE returned_at IS NULL;
CREATE TABLE IF NOT EXISTS maintenance_work_orders (
 id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY, organization_id BIGINT NOT NULL REFERENCES organizations(id),
 asset_id BIGINT NOT NULL REFERENCES assets(id), work_order_number VARCHAR(80) NOT NULL,
 work_type VARCHAR(40) NOT NULL, priority VARCHAR(20) NOT NULL DEFAULT 'normal',
 status VARCHAR(30) NOT NULL DEFAULT 'open', title VARCHAR(240) NOT NULL, description TEXT,
 reported_at TIMESTAMPTZ NOT NULL DEFAULT now(), scheduled_at TIMESTAMPTZ, completed_at TIMESTAMPTZ,
 assigned_vendor_id BIGINT REFERENCES vendors(id), technician_name VARCHAR(180), labor_cost NUMERIC(18,2) DEFAULT 0,
 parts_cost NUMERIC(18,2) DEFAULT 0, currency CHAR(3) NOT NULL DEFAULT 'USD', resolution TEXT,
 UNIQUE(organization_id,work_order_number)
);
CREATE INDEX IF NOT EXISTS idx_work_orders_org_status ON maintenance_work_orders(organization_id,status,reported_at DESC);
CREATE TABLE IF NOT EXISTS asset_movements (
 id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY, organization_id BIGINT NOT NULL REFERENCES organizations(id),
 asset_id BIGINT NOT NULL REFERENCES assets(id), from_room_id BIGINT REFERENCES rooms(id), to_room_id BIGINT REFERENCES rooms(id),
 from_campus_id BIGINT REFERENCES campuses(id), to_campus_id BIGINT REFERENCES campuses(id),
 requested_by VARCHAR(180), approved_by VARCHAR(180), moved_at TIMESTAMPTZ,
 status VARCHAR(24) NOT NULL DEFAULT 'pending', reason TEXT, created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_movements_asset_date ON asset_movements(asset_id,created_at DESC);
CREATE TABLE IF NOT EXISTS inventory_sessions (
 id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY, organization_id BIGINT NOT NULL REFERENCES organizations(id),
 campus_id BIGINT REFERENCES campuses(id), room_id BIGINT REFERENCES rooms(id),
 session_code VARCHAR(80) NOT NULL, title VARCHAR(240) NOT NULL, status VARCHAR(24) NOT NULL DEFAULT 'open',
 started_at TIMESTAMPTZ NOT NULL DEFAULT now(), closed_at TIMESTAMPTZ, created_by VARCHAR(180),
 UNIQUE(organization_id,session_code)
);
CREATE TABLE IF NOT EXISTS inventory_session_items (
 id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY, session_id BIGINT NOT NULL REFERENCES inventory_sessions(id) ON DELETE CASCADE,
 asset_id BIGINT NOT NULL REFERENCES assets(id), expected_room_id BIGINT REFERENCES rooms(id),
 scanned_at TIMESTAMPTZ, scanned_code VARCHAR(160), scan_result VARCHAR(30) NOT NULL DEFAULT 'not_found',
 scanned_by VARCHAR(180), notes TEXT, UNIQUE(session_id,asset_id)
);
CREATE INDEX IF NOT EXISTS idx_inventory_items_session_result ON inventory_session_items(session_id,scan_result);
CREATE TABLE IF NOT EXISTS purchase_orders (
 id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY, organization_id BIGINT NOT NULL REFERENCES organizations(id),
 vendor_id BIGINT REFERENCES vendors(id), order_number VARCHAR(100) NOT NULL, order_date DATE,
 status VARCHAR(30) NOT NULL DEFAULT 'draft', currency CHAR(3) NOT NULL DEFAULT 'USD',
 subtotal NUMERIC(18,2) NOT NULL DEFAULT 0, tax_amount NUMERIC(18,2) NOT NULL DEFAULT 0,
 total_amount NUMERIC(18,2) NOT NULL DEFAULT 0, notes TEXT, UNIQUE(organization_id,order_number)
);
CREATE TABLE IF NOT EXISTS software_licenses (
 id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY, organization_id BIGINT NOT NULL REFERENCES organizations(id),
 asset_id BIGINT REFERENCES assets(id), product_name VARCHAR(240) NOT NULL, publisher VARCHAR(180),
 license_key_ciphertext BYTEA, license_type VARCHAR(40), seats_purchased INTEGER NOT NULL DEFAULT 1,
 seats_assigned INTEGER NOT NULL DEFAULT 0, start_date DATE, expiry_date DATE, renewal_cost NUMERIC(18,2),
 currency CHAR(3) NOT NULL DEFAULT 'USD', status VARCHAR(30) NOT NULL DEFAULT 'active', notes TEXT,
 CHECK(seats_assigned>=0 AND seats_assigned<=seats_purchased)
);
CREATE TABLE IF NOT EXISTS attachments (
 id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY, organization_id BIGINT NOT NULL REFERENCES organizations(id),
 asset_id BIGINT REFERENCES assets(id), work_order_id BIGINT REFERENCES maintenance_work_orders(id),
 original_name VARCHAR(255) NOT NULL, storage_key VARCHAR(500) NOT NULL UNIQUE,
 mime_type VARCHAR(120) NOT NULL, size_bytes BIGINT NOT NULL CHECK(size_bytes>=0),
 sha256 CHAR(64), uploaded_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS audit_events (
 id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY, organization_id BIGINT NOT NULL REFERENCES organizations(id),
 actor VARCHAR(180) NOT NULL, event_type VARCHAR(100) NOT NULL, entity_type VARCHAR(80) NOT NULL,
 entity_id BIGINT, occurred_at TIMESTAMPTZ NOT NULL DEFAULT now(), details JSONB NOT NULL DEFAULT '{}'::jsonb
);
CREATE INDEX IF NOT EXISTS idx_audit_org_time ON audit_events(organization_id,occurred_at DESC);
COMMIT;
