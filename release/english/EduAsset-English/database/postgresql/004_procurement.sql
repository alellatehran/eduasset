-- EduAsset enterprise procurement workflow, PostgreSQL
BEGIN;
CREATE TABLE IF NOT EXISTS purchase_requests (
 id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 organization_id BIGINT NOT NULL REFERENCES organizations(id),
 campus_id BIGINT NOT NULL REFERENCES campuses(id),
 request_number VARCHAR(80) NOT NULL,
 title VARCHAR(240) NOT NULL,
 department VARCHAR(180),
 purpose TEXT,
 priority VARCHAR(24) NOT NULL DEFAULT 'normal',
 status VARCHAR(32) NOT NULL DEFAULT 'pending_approval',
 requested_by BIGINT,
 decided_by BIGINT,
 decision_note TEXT,
 created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
 updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
 UNIQUE(organization_id,request_number)
);
CREATE TABLE IF NOT EXISTS purchase_request_items (
 id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 request_id BIGINT NOT NULL REFERENCES purchase_requests(id) ON DELETE CASCADE,
 item_name VARCHAR(240) NOT NULL,
 quantity NUMERIC(14,3) NOT NULL CHECK(quantity>0),
 unit VARCHAR(40) NOT NULL DEFAULT 'unit',
 estimated_unit_price NUMERIC(18,2) NOT NULL DEFAULT 0 CHECK(estimated_unit_price>=0),
 category_name VARCHAR(180),
 track_as_asset BOOLEAN NOT NULL DEFAULT FALSE,
 notes TEXT
);
CREATE TABLE IF NOT EXISTS purchase_quotes (
 id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 request_id BIGINT NOT NULL REFERENCES purchase_requests(id) ON DELETE CASCADE,
 vendor_id BIGINT NOT NULL REFERENCES vendors(id),
 quote_number VARCHAR(100),
 quote_date DATE,
 total_amount NUMERIC(18,2) NOT NULL CHECK(total_amount>0),
 currency CHAR(3) NOT NULL DEFAULT 'IRR',
 delivery_days INTEGER CHECK(delivery_days IS NULL OR delivery_days>=0),
 valid_until DATE,
 notes TEXT,
 is_selected BOOLEAN NOT NULL DEFAULT FALSE,
 created_by BIGINT,
 created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_purchase_quotes_request_amount ON purchase_quotes(request_id,total_amount);
CREATE TABLE IF NOT EXISTS purchase_orders (
 id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 organization_id BIGINT NOT NULL REFERENCES organizations(id),
 campus_id BIGINT NOT NULL REFERENCES campuses(id),
 request_id BIGINT NOT NULL UNIQUE REFERENCES purchase_requests(id),
 quote_id BIGINT NOT NULL REFERENCES purchase_quotes(id),
 order_number VARCHAR(80) NOT NULL,
 order_date DATE NOT NULL DEFAULT CURRENT_DATE,
 expected_date DATE,
 status VARCHAR(32) NOT NULL DEFAULT 'ordered',
 total_amount NUMERIC(18,2) NOT NULL CHECK(total_amount>=0),
 currency CHAR(3) NOT NULL DEFAULT 'IRR',
 created_by BIGINT,
 created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
 UNIQUE(organization_id,order_number)
);
CREATE TABLE IF NOT EXISTS purchase_order_items (
 id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 order_id BIGINT NOT NULL REFERENCES purchase_orders(id) ON DELETE CASCADE,
 request_item_id BIGINT NOT NULL REFERENCES purchase_request_items(id),
 item_name VARCHAR(240) NOT NULL,
 quantity NUMERIC(14,3) NOT NULL CHECK(quantity>0),
 received_quantity NUMERIC(14,3) NOT NULL DEFAULT 0 CHECK(received_quantity>=0 AND received_quantity<=quantity),
 unit VARCHAR(40) NOT NULL DEFAULT 'unit',
 unit_price NUMERIC(18,2) NOT NULL DEFAULT 0 CHECK(unit_price>=0),
 category_name VARCHAR(180),
 track_as_asset BOOLEAN NOT NULL DEFAULT FALSE
);
CREATE TABLE IF NOT EXISTS goods_receipts (
 id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 order_id BIGINT NOT NULL REFERENCES purchase_orders(id),
 receipt_number VARCHAR(100) NOT NULL UNIQUE,
 received_date DATE NOT NULL DEFAULT CURRENT_DATE,
 received_by BIGINT,
 notes TEXT,
 created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS goods_receipt_items (
 id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 receipt_id BIGINT NOT NULL REFERENCES goods_receipts(id) ON DELETE CASCADE,
 order_item_id BIGINT NOT NULL REFERENCES purchase_order_items(id),
 received_quantity NUMERIC(14,3) NOT NULL CHECK(received_quantity>0),
 item_condition VARCHAR(40) NOT NULL DEFAULT 'good'
);
CREATE TABLE IF NOT EXISTS goods_receipt_item_assets (
 receipt_item_id BIGINT NOT NULL REFERENCES goods_receipt_items(id) ON DELETE CASCADE,
 asset_id BIGINT NOT NULL REFERENCES assets(id),
 PRIMARY KEY(receipt_item_id,asset_id)
);
CREATE INDEX IF NOT EXISTS idx_purchase_requests_status ON purchase_requests(organization_id,campus_id,status,created_at DESC);
CREATE INDEX IF NOT EXISTS idx_purchase_orders_status ON purchase_orders(organization_id,campus_id,status,order_date DESC);
COMMIT;
